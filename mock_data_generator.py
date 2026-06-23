import json
import os
import random
import uuid
import hashlib
from datetime import datetime, timedelta

# Realistic Bangalore Locations with Lat/Lon derived from Theme 1 datasets
LOCATIONS = [
    {"name": "18th Main Road, Block 2, Koramangala, Bengaluru, Karnataka. Pin-560068", "lat": 12.9255567, "lon": 77.618665},
    {"name": "Sarjapura Main Road, The Grove, Janatha Colony, Doddakannelli, Bengaluru. Pin-560035", "lat": 12.9054633, "lon": 77.7007781},
    {"name": "6th Cross Road, Manasa Layout, Nagarbhavi, Bengaluru, Karnataka. Pin-560072", "lat": 12.956521, "lon": 77.5186178},
    {"name": "Coles Road, Bengaluru", "lat": 12.9943783, "lon": 77.61564},
    {"name": "Main Guard Cross Road, Bengaluru", "lat": 12.9815968, "lon": 77.6079858}
]

VIOLATION_TYPES = [
    "TRIPLE_RIDING",
    "NO_HELMET",
    "WRONG_SIDE_DRIVING",
    "ILLEGAL_PARKING",
    "DEFECTIVE_NUMBER_PLATE"
]

def generate_hash(payload):
    payload_str = json.dumps(payload, sort_keys=True).encode('utf-8')
    return hashlib.sha256(payload_str).hexdigest()

def generate_mock_challan(v_type):
    # Determine if it's the NO_HELMET edge case
    is_edge_case = (v_type == "NO_HELMET")
    
    # Specific edge case generation
    if is_edge_case:
        confidence = round(random.uniform(0.45, 0.70), 2)
        vlm_log = {
            "invoked": True,
            "prompt": "Is the rider wearing a safety helmet on their head, or is it a turban?",
            "response": "The rider is wearing a turban. However, the pillion rider is clearly visible and is not wearing a helmet. Violation stands.",
            "final_verdict": "CONFIRMED"
        }
        audit_trail = [
            {"step": "FactExtractor", "detail": "Motorcycle detected", "conf": 0.95},
            {"step": "FactExtractor", "detail": "Person Node 1 detected", "conf": 0.65, "note": "Ambiguous Helmet/Turban"},
            {"step": "LogicEngine", "detail": f"Confidence {confidence} triggers VLM Fallback Router"},
            {"step": "VLMAuditor", "detail": "Confirmed violation based on pillion rider."}
        ]
    else:
        confidence = round(random.uniform(0.85, 0.99), 2)
        vlm_log = {"invoked": False}
        if v_type == "TRIPLE_RIDING":
            audit_trail = [
                {"step": "FactExtractor", "detail": "Motorcycle detected", "conf": 0.98},
                {"step": "FactExtractor", "detail": "3 Person Nodes intersecting Motorcycle", "conf": 0.92},
                {"step": "LogicEngine", "detail": "Rule TRIPLE_RIDING triggered."}
            ]
        elif v_type == "WRONG_SIDE_DRIVING":
            audit_trail = [
                {"step": "IPM_Matrix", "detail": "2D Bbox projected to 3D BEV"},
                {"step": "SpatialEngine", "detail": "Vehicle Vector dot Lane Vector < 0"},
                {"step": "LogicEngine", "detail": "Rule WRONG_SIDE_DRIVING triggered."}
            ]
        elif v_type == "ILLEGAL_PARKING":
            audit_trail = [
                {"step": "FactExtractor", "detail": "Vehicle detected", "conf": 0.96},
                {"step": "SpatialEngine", "detail": "Vehicle bbox intersects No Parking zone spatial boundary"},
                {"step": "LogicEngine", "detail": "Rule ILLEGAL_PARKING triggered."}
            ]
        elif v_type == "DEFECTIVE_NUMBER_PLATE":
            audit_trail = [
                {"step": "FactExtractor", "detail": "Vehicle detected", "conf": 0.94},
                {"step": "ANPR_Engine", "detail": "Plate character segmentation confidence below threshold (45%)"},
                {"step": "LogicEngine", "detail": "Rule DEFECTIVE_NUMBER_PLATE triggered."}
            ]
        else:
            audit_trail = [
                {"step": "FactExtractor", "detail": "Vehicle detected", "conf": confidence},
                {"step": "LogicEngine", "detail": "Standard rules evaluated."}
            ]

    # Assign correct image and attribution based on violation
    script_dir = os.path.dirname(os.path.abspath(__file__))
    MEDIA_DIR = os.path.join(script_dir, "media")
    
    if v_type == "NO_HELMET":
        image_name = "no-helmet.jpg"
        image_attribution = "Credit: Team-BHP"
    elif v_type == "TRIPLE_RIDING":
        image_name = "cctv_triple_riding.png"
        image_attribution = "Credit: AI Generated"
    elif v_type == "WRONG_SIDE_DRIVING":
        image_name = "wrong-side-driving-1.jpg"
        image_attribution = "[Credit: Team-BHP](https://www.team-bhp.com/news/bangalore-its-pandemic-driving-wrong-side-there-cure)"
    elif v_type == "ILLEGAL_PARKING":
        image_name = "cctv_illegal_parking.png"
        image_attribution = "Credit: AI Generated"
    elif v_type == "DEFECTIVE_NUMBER_PLATE":
        image_name = random.choice(["cctv_defective_plate_1.png", "cctv_defective_plate_2.png"])
        image_attribution = "Credit: AI Generated"
    else:
        image_name = "no-helmet.jpg"
        image_attribution = "Credit: Team-BHP"
        
    image_path = os.path.join(MEDIA_DIR, image_name)
    
    # Fallback/prioritize blurred version of images if they exist
    base_img, ext_img = os.path.splitext(image_path)
    blurred_path = f"{base_img}_blurred{ext_img}"
    if os.path.exists(blurred_path):
        image_path = blurred_path

    loc = random.choice(LOCATIONS)
    dev_id = random.randint(100, 110)
    
    # Create base payload
    payload = {
        "challan_id": f"CHL-{uuid.uuid4().hex[:8].upper()}",
        "device_id": f"CAM-BLR-{dev_id}",
        "federated_model_version": f"v1.4.{dev_id % 5}",
        "timestamp": (datetime.now() - timedelta(minutes=random.randint(1, 60))).isoformat(),
        "location": loc["name"],
        "lat": loc["lat"],
        "lon": loc["lon"],
        "violation_type": v_type,
        "anpr_read": f"KA {random.randint(1, 10):02d} {random.choice(['AB', 'CD', 'EQ', 'MN'])} {random.randint(1000, 9999)}",
        "confidence_score": confidence,
        "audit_trail": audit_trail,
        "vlm_auditor_log": vlm_log,
        "evidence_image": image_path,
        "image_attribution": image_attribution
    }

    payload["cryptographic_signature"] = generate_hash(payload)
    payload["ledger_entry"] = f"QLDB-BLOCK-{uuid.uuid4().hex[:12].upper()}"
    return payload

def generate_batch(count=5):
    batch = []
    for v_type in VIOLATION_TYPES:
        batch.append(generate_mock_challan(v_type))
        
    random.shuffle(batch)
    return batch

if __name__ == "__main__":
    data = generate_batch(5)
    print(json.dumps(data, indent=2))

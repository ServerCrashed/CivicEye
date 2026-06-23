import streamlit as st
import json
import time
import os
import pandas as pd
from mock_data_generator import generate_batch

st.set_page_config(page_title="CivicEye - Dashboard", layout="wide")

# Custom CSS
st.markdown("""
<style>
    .kpi-container {
        display: flex;
        justify-content: space-around;
        background-color: #1E1E24;
        padding: 15px;
        border-radius: 10px;
        margin-bottom: 20px;
    }
    .kpi-box {
        text-align: center;
        color: #FFFFFF;
    }
    .kpi-value {
        font-size: 24px;
        font-weight: bold;
        color: #4CAF50;
    }
    .kpi-label {
        font-size: 14px;
        color: #A0A0A0;
    }
    .ledger-box {
        background-color: #2E2E38;
        padding: 10px;
        border-radius: 5px;
        font-family: monospace;
        font-size: 12px;
        margin-top: 10px;
    }
</style>
""", unsafe_allow_html=True)

if 'challans' not in st.session_state:
    st.session_state.challans = generate_batch(5)
    st.session_state.selected_challan = None
    st.session_state.kpi_processed = 3142
    st.session_state.kpi_rejections = 142
    st.session_state.kpi_federated_syncs = 84

def load_image(path):
    try:
        from PIL import Image
        return Image.open(path)
    except Exception as e:
        return None

# --- Top Header & KPIs ---
st.title("🚦 Neuro-Symbolic Traffic Control Center")

st.markdown(f"""
<div class="kpi-container">
    <div class="kpi-box"><div class="kpi-value">{len(st.session_state.challans)}</div><div class="kpi-label">Pending Review</div></div>
    <div class="kpi-box"><div class="kpi-value">{st.session_state.kpi_processed}</div><div class="kpi-label">Total Processed (Today)</div></div>
    <div class="kpi-box"><div class="kpi-value">{st.session_state.kpi_rejections}</div><div class="kpi-label">Officer Rejections (Feedback)</div></div>
    <div class="kpi-box"><div class="kpi-value">{st.session_state.kpi_federated_syncs}</div><div class="kpi-label">Federated Edge Syncs</div></div>
</div>
""", unsafe_allow_html=True)

col_queue, col_viewer, col_sidebar = st.columns([2, 4, 1.5])

# --- Queue Panel ---
with col_queue:
    st.subheader("Incoming Queue")
    if not st.session_state.challans:
        st.success("Queue is empty! All challans processed.")
        if st.button("Fetch New Batch", width='stretch'):
            st.session_state.challans = generate_batch(5)
            st.rerun()
            
    for idx, c in enumerate(st.session_state.challans):
        is_edge = c['vlm_auditor_log']['invoked']
        icon = "⚠️" if is_edge else "✅"
        
        button_label = f"{icon} {c['anpr_read']} - {c['violation_type'].replace('_', ' ')}"
        if st.button(button_label, key=f"btn_{c['challan_id']}", width='stretch'):
            st.session_state.selected_challan = c

# --- Main Evidence Viewer ---
with col_viewer:
    c = st.session_state.selected_challan
    if c is not None:
        st.header(f"Incident: {c['challan_id']}")
        
        ev_img, ev_meta = st.columns([1, 1])
        
        with ev_img:
            img = load_image(c['evidence_image'])
            if img:
                st.image(img, caption="Anonymized Evidence Image (Faces Blurred)", width='stretch')
                st.markdown(f"<p style='text-align: right; font-size: 10px; color: gray;'>{c.get('image_attribution', '')}</p>", unsafe_allow_html=True)
            else:
                st.error("Image file not found at path.")
                
            mapmyindia_key = None
            try:
                mapmyindia_key = st.secrets.get("MAPMYINDIA_API_KEY")
            except Exception:
                pass
            if not mapmyindia_key:
                mapmyindia_key = os.environ.get("MAPMYINDIA_API_KEY")
                
            if mapmyindia_key:
                map_html = f"""
                <html>
                  <head>
                    <style>
                      html, body, #map {{ margin: 0; padding: 0; width: 100%; height: 100%; }}
                    </style>
                    <script src="https://apis.mappls.com/advancedmaps/api/{mapmyindia_key}/map_sdk?layer=vector&v=3.0"></script>
                  </head>
                  <body>
                    <div id="map"></div>
                    <script>
                      try {{
                        var mapInstance;
                        var centerCoords = {{"lat": {c['lat']}, "lng": {c['lon']}}};
                        if (typeof mappls !== 'undefined') {{
                          mapInstance = new mappls.Map('map', {{
                              center: centerCoords,
                              zoom: 15,
                              zoomControl: false
                          }});
                          new mappls.Marker({{
                              map: mapInstance,
                              position: centerCoords
                          }});
                        }} else if (typeof MapmyIndia !== 'undefined') {{
                          mapInstance = new MapmyIndia.Map('map', {{
                              center: centerCoords,
                              zoom: 15,
                              zoomControl: false
                          }});
                          new MapmyIndia.Marker({{
                              map: mapInstance,
                              position: centerCoords
                          }});
                        }}
                      }} catch (e) {{
                        document.getElementById('map').innerHTML = "<div style='color:red;padding:10px;'>MapmyIndia SDK failed to initialize</div>";
                      }}
                    </script>
                  </body>
                </html>
                """
                st.iframe(map_html, height=250)
            else:
                map_data = pd.DataFrame({'lat': [c['lat']], 'lon': [c['lon']]})
                st.map(map_data, zoom=14, width='stretch')
                
        with ev_meta:
            st.metric(label="Vehicle License Plate (ANPR)", value=c['anpr_read'])
            st.write(f"**Violation:** {c['violation_type'].replace('_', ' ')}")
            st.write(f"**Location:** {c['location']}")
            st.write(f"**Timestamp:** {c['timestamp']}")
            
            conf = c['confidence_score']
            color = "green" if conf > 0.75 else "orange"
            st.markdown(f"**Perception Confidence:** <span style='color:{color}'>{conf*100}%</span>", unsafe_allow_html=True)
            
            st.markdown("---")
            st.subheader("Legal Audit Trail (Neuro-Symbolic)")
            st.json(c['audit_trail'])
            
            st.markdown("---")
            st.subheader("Blockchain Cryptographic Ledger")
            st.markdown(f"""
            <div class="ledger-box">
            <b>Signature:</b> {c['cryptographic_signature'][:32]}...<br>
            <b>Block Ref:</b> {c['ledger_entry']}<br>
            <b>Status:</b> Immutable
            </div>
            """, unsafe_allow_html=True)

        if c['vlm_auditor_log']['invoked']:
            st.warning("⚠️ Edge Case Detected - VLM Auditor Invoked")
            with st.expander("View VLM Auditor Logs", expanded=True):
                st.write("**Prompt sent to VLM:**")
                st.info(c['vlm_auditor_log']['prompt'])
                st.write("**VLM Semantic Reasoning:**")
                st.success(c['vlm_auditor_log']['response'])

        st.markdown("---")
        st.subheader("Officer Action")
        
        action_col1, action_col2 = st.columns(2)
        with action_col1:
            if st.button("✅ Approve & Dispatch E-Challan", type="primary", width='stretch'):
                st.session_state.challans = [x for x in st.session_state.challans if x['challan_id'] != c['challan_id']]
                st.session_state.selected_challan = None
                st.session_state.kpi_processed += 1
                st.success(f"E-Challan dispatched to NIC/VAHAN for {c['anpr_read']}!")
                time.sleep(1)
                st.rerun()
                
        with action_col2:
            reject_reason = st.text_input("Rejection Feedback (Required for ML Loop)", key="rej_input")
            if st.button("❌ Reject & Discard", width='stretch'):
                if not reject_reason:
                    st.error("Please provide a reason to train the ML pipeline.")
                else:
                    st.toast("LLM categorizing feedback...", icon="🤖")
                    time.sleep(1)
                    st.session_state.challans = [x for x in st.session_state.challans if x['challan_id'] != c['challan_id']]
                    st.session_state.selected_challan = None
                    st.session_state.kpi_processed += 1
                    st.session_state.kpi_rejections += 1
                    
                    st.success(f"Ticket Rejected.\n\n**LLM Tag:** `FALSE_POSITIVE_EDGE_CASE`\n\n**Action:** Local perception model parameters at `{c['device_id']}` staged for federated retraining.")
                    time.sleep(3)
                    st.rerun()
    else:
        st.info("Select a Draft E-Challan from the queue to review.")

# --- System Status Sidebar ---
with col_sidebar:
    st.subheader("System Status")
    st.write("**Federated Learning Network**")
    if c is not None:
        st.success(f"Node {c['device_id']}: ONLINE\n\nModel Ver: `{c['federated_model_version']}`")
    st.info("Node CAM-BLR-12: Syncing Weights...")
    st.info("Node CAM-BLR-04: Active")
    st.info("Node CAM-BLR-55: Active")
    
    st.markdown("---")
    st.write("**VLM API Status**")
    st.success("Latency: 45ms (Healthy)")

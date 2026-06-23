import cv2
import os
import glob

def blur_faces(image_path):
    print(f"Processing {image_path}")
    image = cv2.imread(image_path)
    if image is None:
        print(f"Failed to load {image_path}")
        return

    # Load the Haar Cascades for both frontal and profile faces
    cascade_dir = cv2.data.haarcascades
    frontal_cascade = cv2.CascadeClassifier(cascade_dir + 'haarcascade_frontalface_default.xml')
    profile_cascade = cv2.CascadeClassifier(cascade_dir + 'haarcascade_profileface.xml')
    
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Try standard detection
    faces = []
    
    faces_frontal = frontal_cascade.detectMultiScale(gray, scaleFactor=1.05, minNeighbors=3, minSize=(10, 10))
    if len(faces_frontal) > 0:
        faces.extend(faces_frontal)
        
    faces_profile = profile_cascade.detectMultiScale(gray, scaleFactor=1.05, minNeighbors=3, minSize=(10, 10))
    if len(faces_profile) > 0:
        faces.extend(faces_profile)
        
    # If no faces detected with standard settings, try more aggressive parameters
    if len(faces) == 0:
        faces_front_agg = frontal_cascade.detectMultiScale(gray, scaleFactor=1.03, minNeighbors=1, minSize=(8, 8))
        if len(faces_front_agg) > 0:
            faces.extend(faces_front_agg)
            
        faces_profile_agg = profile_cascade.detectMultiScale(gray, scaleFactor=1.03, minNeighbors=1, minSize=(8, 8))
        if len(faces_profile_agg) > 0:
            faces.extend(faces_profile_agg)

    if len(faces) > 0:
        for (x, y, w, h) in faces:
            # Expand bounding box slightly
            x = max(0, x - int(w * 0.2))
            y = max(0, y - int(h * 0.2))
            w = min(image.shape[1] - x, int(w * 1.4))
            h = min(image.shape[0] - y, int(h * 1.4))

            if w > 0 and h > 0:
                face_roi = image[y:y+h, x:x+w]
                # Apply a strong Gaussian blur
                blurred_roi = cv2.GaussianBlur(face_roi, (99, 99), 30)
                image[y:y+h, x:x+w] = blurred_roi

        # Save to a new file
        base, ext = os.path.splitext(image_path)
        if not base.endswith("_blurred"):
            output_path = f"{base}_blurred{ext}"
        else:
            output_path = image_path
        cv2.imwrite(output_path, image)
        print(f"Blurred {len(faces)} faces in {image_path} and saved to {output_path}")
    else:
        # Save a copy with '_blurred' suffix
        base, ext = os.path.splitext(image_path)
        if not base.endswith("_blurred"):
            output_path = f"{base}_blurred{ext}"
            cv2.imwrite(output_path, image)
            print(f"No faces found in {image_path}. Saved copy to {output_path}")
        else:
            print(f"No faces found in already blurred file {image_path}")

def main():
    media_dir = "./media"
    if not os.path.exists(media_dir):
            media_dir = "."
    extensions = ["*.jpg", "*.jpeg", "*.png", "*.webp"]
    
    for ext in extensions:
        for file in glob.glob(os.path.join(media_dir, ext)):
            # Avoid processing files that are already blurred versions
            if not os.path.splitext(file)[0].endswith("_blurred"):
                blur_faces(file)

if __name__ == "__main__":
    main()

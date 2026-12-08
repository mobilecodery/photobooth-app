import cv2
import customtkinter as ctk
from PIL import Image
import time
import os
import numpy as np
import random


# ============================================================
# 1. AUTOMATIC DIRECTORY SETUP
# ============================================================

script_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(script_dir)

# Everything is saved inside this folder
output_folder = os.path.join(script_dir, "captures")

if not os.path.exists(output_folder):
    os.makedirs(output_folder)

print("==========================================")
print("PHOTOBOOTH")
print("==========================================")
print(f"Captures folder: {output_folder}")


# ============================================================
# 2. APP SETUP
# ============================================================

ctk.set_appearance_mode("System")

app = ctk.CTk()
app.title("Photobooth")
app.geometry("800x650")
app.configure(fg_color="#D5C3AE")


# ============================================================
# 3. APP ICON
# ============================================================

try:
    app.iconbitmap(os.path.join(script_dir, "cameraa.ico"))
except Exception as e:
    print("Icon load failed:", e)


# ============================================================
# 4. LOAD FACE DETECTOR
# ============================================================

face_cascade_path = os.path.join(
    script_dir,
    "haarcascade_frontalface_default.xml"
)

face_cascade = cv2.CascadeClassifier(face_cascade_path)

if face_cascade.empty():
    print("WARNING: Could not load face detector.")


# ============================================================
# 5. LOAD HEARTS OVERLAY
# ============================================================

hearts_path = os.path.join(script_dir, "hearts.png")

hearts_overlay = cv2.imread(
    hearts_path,
    cv2.IMREAD_UNCHANGED
)

if hearts_overlay is None:
    print("WARNING: Could not find 'hearts.png'.")


# ============================================================
# 6. HEART ANIMATION MEMORY
# ============================================================

floating_hearts = []

for i in range(5):

    floating_hearts.append({
        "x_offset": random.randint(-80, 80),
        "y_start": random.randint(-120, -40),
        "current_y": 0,
        "size_scale": random.uniform(0.3, 0.7),
        "speed": random.randint(2, 5),
        "opacity_fade": random.uniform(0.4, 1.0)
    })


# ============================================================
# 7. CAMERA SETUP
# ============================================================

video_capture = cv2.VideoCapture(0)

if not video_capture.isOpened():
    print("ERROR: Could not open camera.")
else:
    print("Camera opened successfully.")

video_capture.set(
    cv2.CAP_PROP_FRAME_WIDTH,
    1280
)

video_capture.set(
    cv2.CAP_PROP_FRAME_HEIGHT,
    720
)


# ============================================================
# 8. GLOBAL CAMERA / RECORDING VARIABLES
# ============================================================

is_recording = False
video_writer = None

current_filter = "Normal"


# ============================================================
# 9. UI LAYOUT
# ============================================================

app.rowconfigure(0, weight=1)
app.rowconfigure(1, weight=0)

app.columnconfigure(0, weight=1)


# ============================================================
# 10. CAMERA DISPLAY
# ============================================================

video_label = ctk.CTkLabel(
    app,
    text="",
    fg_color="#79141B"
)

video_label.grid(
    row=0,
    column=0,
    sticky="nsew",
    pady=(20, 10),
    padx=25
)


# ============================================================
# 11. CONTROL PANEL
# ============================================================

control_panel = ctk.CTkFrame(
    app,
    fg_color="transparent"
)

control_panel.grid(
    row=1,
    column=0,
    sticky="ew",
    padx=20,
    pady=(5, 25)
)


# ============================================================
# 12. MODE
# ============================================================

mode_var = ctk.StringVar(
    value="Photo"
)


# ============================================================
# 13. FILTER FUNCTION
# ============================================================

def change_filter(choice):

    global current_filter

    current_filter = choice

    print(f"Filter changed to: {current_filter}")


# ============================================================
# 14. EFFECTS DROPDOWN
# ============================================================

effects_button = ctk.CTkOptionMenu(
    control_panel,

    values=[
        "Normal",
        "Hearts AR",
        "Pink Tint",
        "B&W",
        "Sepia"
    ],

    command=change_filter,

    fg_color="#79141B",
    button_color="#79141B",
    button_hover_color="#2D0A11",

    dropdown_fg_color="#D5C3AE",
    dropdown_text_color="#2D0A11",
    dropdown_hover_color="#C87C79",

    text_color="#D5C3AE",

    font=("Arial", 14, "bold"),
    dropdown_font=("Arial", 12)
)

effects_button.set("Normal")

effects_button.pack(
    side="left",
    padx=20,
    pady=10
)


# ============================================================
# 15. HEARTS AR FILTER
# ============================================================

def apply_hearts_filter(img):

    if (
        hearts_overlay is None
        or face_cascade is None
        or face_cascade.empty()
    ):
        return img

    img_h, img_w, _ = img.shape

    gray = cv2.cvtColor(
        img,
        cv2.COLOR_BGR2GRAY
    )

    faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=1.05,
        minNeighbors=4,
        minSize=(30, 30)
    )

    for (x, y, w, h) in faces:

        head_cx = x + (w // 2)
        head_cy = y - int(h * 0.2)

        for heart in floating_hearts:

            # ------------------------------------------------
            # Update animation
            # ------------------------------------------------

            heart["current_y"] += heart["speed"]

            heart["opacity_fade"] -= 0.012

            # ------------------------------------------------
            # Reset heart
            # ------------------------------------------------

            if (
                heart["current_y"] > 180
                or heart["opacity_fade"] <= 0
            ):

                heart["current_y"] = 0

                heart["opacity_fade"] = random.uniform(
                    0.6,
                    1.0
                )

                heart["x_offset"] = random.randint(
                    -80,
                    80
                )

                heart["speed"] = random.randint(
                    2,
                    5
                )

                heart["size_scale"] = random.uniform(
                    0.3,
                    0.7
                )

            # ------------------------------------------------
            # Calculate heart size
            # ------------------------------------------------

            overlay_w = int(
                w * heart["size_scale"]
            )

            overlay_h = overlay_w

            if overlay_w <= 0:
                continue

            # ------------------------------------------------
            # Position
            # ------------------------------------------------

            x1 = (
                head_cx
                + heart["x_offset"]
                - (overlay_w // 2)
            )

            y1 = (
                head_cy
                + heart["y_start"]
                - heart["current_y"]
                - (overlay_h // 2)
            )

            x2 = x1 + overlay_w
            y2 = y1 + overlay_h

            # ------------------------------------------------
            # Make sure heart stays inside frame
            # ------------------------------------------------

            if (
                x1 < 0
                or y1 < 0
                or x2 > img_w
                or y2 > img_h
            ):
                continue

            # ------------------------------------------------
            # Resize heart
            # ------------------------------------------------

            resized_heart = cv2.resize(
                hearts_overlay,
                (overlay_w, overlay_h)
            )

            overlay_color = resized_heart[:, :, :3]

            # ------------------------------------------------
            # Alpha blending
            # ------------------------------------------------

            if resized_heart.shape[2] == 4:

                alpha_mask = (
                    resized_heart[:, :, 3] / 255.0
                ) * heart["opacity_fade"]

                for c in range(3):

                    img[
                        y1:y2,
                        x1:x2,
                        c
                    ] = (
                        (1.0 - alpha_mask)
                        * img[y1:y2, x1:x2, c]
                        +
                        alpha_mask
                        * overlay_color[:, :, c]
                    )

            else:

                gray_h = cv2.cvtColor(
                    resized_heart,
                    cv2.COLOR_BGR2GRAY
                )

                _, binary_m = cv2.threshold(
                    gray_h,
                    240,
                    255,
                    cv2.THRESH_BINARY_INV
                )

                mask = (
                    binary_m / 255.0
                ) * heart["opacity_fade"]

                for c in range(3):

                    img[
                        y1:y2,
                        x1:x2,
                        c
                    ] = (
                        (1.0 - mask)
                        * img[y1:y2, x1:x2, c]
                        +
                        mask
                        * overlay_color[:, :, c]
                    )

    return img


# ============================================================
# 16. FILTER PROCESSING
# ============================================================

def apply_current_filter(frame):

    if current_filter == "B&W":

        gray = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2GRAY
        )

        frame = cv2.cvtColor(
            gray,
            cv2.COLOR_GRAY2BGR
        )

    elif current_filter == "Sepia":

        kernel = np.array([
            [0.272, 0.534, 0.131],
            [0.349, 0.686, 0.168],
            [0.393, 0.769, 0.189]
        ])

        frame = cv2.transform(
            frame,
            kernel
        )

        # Keep values valid
        frame = np.clip(
            frame,
            0,
            255
        ).astype(np.uint8)

    elif current_filter == "Pink Tint":

        b, g, r = cv2.split(frame)

        r = cv2.add(
            r,
            45
        )

        frame = cv2.merge(
            (b, g, r)
        )

    elif current_filter == "Hearts AR":

        frame = apply_hearts_filter(
            frame
        )

    return frame


# ============================================================
# 17. START VIDEO RECORDING
# ============================================================

def start_recording():

    global is_recording
    global video_writer

    # --------------------------------------------------------
    # Create unique filename
    # --------------------------------------------------------

    video_filename = os.path.join(
        output_folder,
        f"video_{int(time.time() * 1000)}.avi"
    )

    # --------------------------------------------------------
    # XVID codec
    # --------------------------------------------------------

    fourcc = cv2.VideoWriter_fourcc(
        *"XVID"
    )

    # --------------------------------------------------------
    # Create writer
    # --------------------------------------------------------

    video_writer = cv2.VideoWriter(
        video_filename,
        fourcc,
        20.0,
        (1280, 720)
    )

    # --------------------------------------------------------
    # Check writer
    # --------------------------------------------------------

    if not video_writer.isOpened():

        print(
            "ERROR: Could not create video file."
        )

        video_writer.release()
        video_writer = None

        is_recording = False

        return

    # --------------------------------------------------------
    # Start recording
    # --------------------------------------------------------

    is_recording = True

    action_button.configure(
        fg_color="red",
        hover_color="#8B0000",
        text="■"
    )

    print("==========================================")
    print("VIDEO RECORDING STARTED")
    print(f"Saving to: {video_filename}")
    print("==========================================")


# ============================================================
# 18. STOP VIDEO RECORDING
# ============================================================

def stop_recording():

    global is_recording
    global video_writer

    is_recording = False

    action_button.configure(
        fg_color="#79141B",
        hover_color="#2D0A11",
        text="●"
    )

    # --------------------------------------------------------
    # Finalize video
    # --------------------------------------------------------

    if video_writer is not None:

        video_writer.release()

        video_writer = None

        print("==========================================")
        print("VIDEO RECORDING STOPPED")
        print("Video saved inside:")
        print(output_folder)
        print("==========================================")


# ============================================================
# 19. MODE SWITCH
# ============================================================

def toggle_mode(*args):

    if mode_var.get() == "Video":

        action_button.configure(
            text="●",
            fg_color="#79141B",
            hover_color="#2D0A11"
        )

        print("Mode: VIDEO")

    else:

        # If switching back to photo while recording,
        # stop the recording first.
        if is_recording:
            stop_recording()

        action_button.configure(
            text="📸",
            fg_color="#79141B",
            hover_color="#2D0A11"
        )

        print("Mode: PHOTO")


# ============================================================
# 20. MODE SWITCH BUTTON
# ============================================================

mode_switch = ctk.CTkSegmentedButton(
    control_panel,

    values=[
        "Photo",
        "Video"
    ],

    command=toggle_mode,

    variable=mode_var,

    selected_color="#79141B",
    selected_hover_color="#2D0A11",

    fg_color="#8B6D55",

    unselected_color="#8B6D55",
    unselected_hover_color="#2D0A11",

    text_color="#D5C3AE"
)

mode_switch.pack(
    side="right",
    padx=20,
    pady=10
)


# ============================================================
# 21. MAIN ACTION BUTTON
# ============================================================

def handle_action():

    global is_recording
    global video_writer

    # --------------------------------------------------------
    # Get current camera frame
    # --------------------------------------------------------

    ret, frame = video_capture.read()

    if not ret:

        print(
            "ERROR: Could not read camera frame."
        )

        return

    # --------------------------------------------------------
    # Mirror camera
    # --------------------------------------------------------

    frame = cv2.flip(
        frame,
        1
    )

    # --------------------------------------------------------
    # Apply filter
    # --------------------------------------------------------

    frame = apply_current_filter(
        frame
    )

    # ========================================================
    # PHOTO MODE
    # ========================================================

    if mode_var.get() == "Photo":

        filename = os.path.join(
            output_folder,
            f"photo_{int(time.time() * 1000)}.png"
        )

        success = cv2.imwrite(
            filename,
            frame
        )

        if success:

            print("==========================================")
            print("PHOTO SAVED")
            print(filename)
            print("==========================================")

        else:

            print(
                "ERROR: Could not save photo."
            )

    # ========================================================
    # VIDEO MODE
    # ========================================================

    elif mode_var.get() == "Video":

        # ----------------------------------------------------
        # First click = START
        # Second click = STOP
        # ----------------------------------------------------

        if not is_recording:

            start_recording()

        else:

            stop_recording()


# ============================================================
# 22. ACTION BUTTON
# ============================================================

action_button = ctk.CTkButton(
    control_panel,

    text="📸",

    width=70,
    height=70,

    corner_radius=35,

    fg_color="#79141B",
    hover_color="#2D0A11",

    text_color="#C87C79",

    font=(
        "Arial",
        22,
        "bold"
    ),

    command=handle_action
)

action_button.pack(
    side="left",
    expand=True,
    pady=10
)


# ============================================================
# 23. LIVE CAMERA FEED
# ============================================================

def update_camera_feed():

    global is_recording
    global video_writer

    # --------------------------------------------------------
    # Read camera
    # --------------------------------------------------------

    ret, frame = video_capture.read()

    if ret:

        # ----------------------------------------------------
        # Mirror camera
        # ----------------------------------------------------

        frame = cv2.flip(
            frame,
            1
        )

        # ----------------------------------------------------
        # Apply filter
        # ----------------------------------------------------

        frame = apply_current_filter(
            frame
        )

        # ====================================================
        # SAVE VIDEO FRAME
        # ====================================================

        if (
            is_recording
            and video_writer is not None
        ):

            recording_frame = cv2.resize(
                frame,
                (1280, 720)
            )

            video_writer.write(
                recording_frame
            )

        # ====================================================
        # DISPLAY CAMERA
        # ====================================================

        target_w = video_label.winfo_width()
        target_h = video_label.winfo_height()

        if (
            target_w <= 1
            or target_h <= 1
        ):

            target_w = 600
            target_h = 400

        resized = cv2.resize(
            frame,
            (
                target_w,
                target_h
            )
        )

        # OpenCV BGR -> RGB
        cv_image = cv2.cvtColor(
            resized,
            cv2.COLOR_BGR2RGB
        )

        pil_image = Image.fromarray(
            cv_image
        )

        tk_image = ctk.CTkImage(
            light_image=pil_image,
            dark_image=pil_image,
            size=(
                target_w,
                target_h
            )
        )

        video_label.configure(
            image=tk_image
        )

        video_label.image = tk_image

    else:

        print(
            "WARNING: Camera frame unavailable."
        )

    # --------------------------------------------------------
    # Run again after 10 ms
    # --------------------------------------------------------

    video_label.after(
        10,
        update_camera_feed
    )


# ============================================================
# 24. CLEAN EXIT
# ============================================================

def close_app():

    global is_recording
    global video_writer

    print("Closing Photobooth...")

    # Stop recording if necessary
    if is_recording:

        stop_recording()

    # Release camera
    if video_capture is not None:

        video_capture.release()

    # Destroy application
    app.destroy()


# ============================================================
# 25. START APPLICATION
# ============================================================

app.protocol(
    "WM_DELETE_WINDOW",
    close_app
)

app.lift()

app.attributes(
    "-topmost",
    True
)

app.attributes(
    "-topmost",
    False
)

# Start live camera
update_camera_feed()

# Start application
app.mainloop()
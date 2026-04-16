# import cv2
# from ultralytics import YOLO
#
# model = YOLO("base/service/model/yolov8n.pt")
#
# def add_detection(source, name):
#     cap = cv2.VideoCapture(source)
#     frameRate = 1  # Frames per second to process
#     sec = round(0 + frameRate, 1)
#
#     # Valid class IDs based on your model's output
#     classes_id = [1, 2, 3, 5, 7]
#
#     hasFrames, image = cap.read()
#     if not hasFrames:
#         print("Error: Unable to read the video source.")
#         return
#
#     height, width, _ = image.shape
#     fourcc = cv2.VideoWriter_fourcc(*'XVID')  # Codec for AVI format
#     output_video_filename = f'base/static/adminResourses/avi_video/output_video_{name}.avi'
#     video = cv2.VideoWriter(output_video_filename, fourcc, frameRate,
#                             (width, height))
#
#     while True:
#         cap.set(cv2.CAP_PROP_POS_MSEC, sec * 1000)
#         hasFrames, image = cap.read()
#         if not hasFrames:
#             break  # Stop if no more frames
#
#         results_list = model.track(image, classes=classes_id, persist=True)
#         for results in results_list:
#             annotated_frame = results.plot()
#             video.write(annotated_frame)
#
#             # Dictionary to store counts for each class in the frame
#             class_counts = {model.names[class_id]: 0 for class_id in classes_id
#                             if class_id < len(model.names)}
#
#             # Loop through detected objects and count them
#             for box in results.boxes:
#                 class_id = int(box.cls)  # Get class ID
#
#                 if class_id in classes_id and class_id < len(model.names):
#                     class_name = model.names[class_id]
#                     class_counts[class_name] += 1
#                 else:
#                     print(
#                         f"Warning: Detected class ID {class_id} is out of range!")
#
#             # Print class counts for debugging
#             print(f"Counts for frame {sec}:")
#             for class_name, count in class_counts.items():
#                 print(f"{class_name}: {count}")
#
#         sec = round(sec + frameRate, 2)
#     cap.release()
#     video.release()
#     cv2.destroyAllWindows()
#     print(f"Processing complete. Video saved at {output_video_filename}")
#     return class_name,count
#
# import os
# from moviepy import VideoFileClip
#
# avi_folder = "base/static/adminResourses/avi_video/"
# output_folder = "base/static/adminResourses/output/"
#
#
# def avi_to_mp4():
#     # Iterate through all files in the AVI folder
#     for filename in os.listdir(avi_folder):
#         if filename.endswith(".avi"):
#             # Get the full path of the input and output files
#             input_path = os.path.join(avi_folder, filename)
#             output_name = os.path.splitext(filename)[0] + ".mp4"
#             output_path = os.path.join(output_folder, output_name)
#
#             # Convert AVI to MP4
#             clip = VideoFileClip(input_path)
#             clip.write_videofile(output_path)
#
#             print(f"Converted {filename} to {output_name}")
#
#
# ### Vehicle Count ###
#
#
import sys
import os
import cv2
import math
import numpy as np
from ultralytics import YOLO
import cvzone
# from moviepy import VideoFileClip

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, BASE_DIR)


from base.service.sort.sort import Sort

video_path = os.path.join(BASE_DIR, "base/static/adminResources/input/veh2.mp4")
cap = cv2.VideoCapture(video_path)

model = YOLO("model/yolov8n.pt")

class_file = "model/classes.txt"
with open(class_file, 'r') as f:
    classnames = f.read().splitlines()

tracker = Sort(max_age=30, min_hits=3)

ret, frame = cap.read()
if not ret:
    print("Error: Unable to read video file.")
    sys.exit(1)

counter = {cls: set() for cls in ["bicycle", "car", "motorcycle", "bus", "truck"]}
seen_ids = {}
id_lost_tracker = {}

while True:
    ret, frame = cap.read()
    if not ret:
        cap = cv2.VideoCapture(video_path)
        continue

    detections = np.empty((0, 6))
    result = model(frame, stream=True)

    for info in result:
        boxes = info.boxes
        for box in boxes:
            x1, y1, x2, y2 = box.xyxy[0]
            conf = box.conf[0]
            classindex = box.cls[0]

            conf = math.ceil(conf * 100)
            classindex = int(classindex)
            objectdetect = classnames[classindex]

            if objectdetect in counter and conf > 60:
                x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                new_detections = np.array([x1, y1, x2, y2, conf, classindex])
                detections = np.vstack((detections, new_detections))

    track_result = tracker.update(detections[:, :5])
    current_ids = {cls: set() for cls in counter}

    for results, classindex in zip(track_result, detections[:, 5]):
        x1, y1, x2, y2, id = results
        x1, y1, x2, y2, id = int(x1), int(y1), int(x2), int(y2), int(id)
        obj_class = classnames[int(classindex)]

        if obj_class in counter:
            current_ids[obj_class].add(id)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 3)
            cvzone.putTextRect(frame, f'{id}', [x1 + 8, y1 - 12], thickness=2, scale=1.5)

            if id not in counter[obj_class]:
                if seen_ids.get(id, 0) > 3:
                    counter[obj_class].add(id)
                seen_ids[id] = seen_ids.get(id, 0) + 1

    lost_ids = set(seen_ids.keys()) - {id for ids in current_ids.values() for id in ids}
    for lost_id in lost_ids:
        id_lost_tracker[lost_id] = id_lost_tracker.get(lost_id, 0) + 1
        if id_lost_tracker[lost_id] > 10:
            seen_ids.pop(lost_id, None)
            id_lost_tracker.pop(lost_id, None)

    for present_id in {id for ids in current_ids.values() for id in ids}:
        id_lost_tracker.pop(present_id, None)

    y_offset = 34
    for vehicle_type, ids in counter.items():
        cvzone.putTextRect(frame, f'{vehicle_type.capitalize()}s = {len(ids)}', [30, y_offset], thickness=3, scale=1.8, border=2)
        y_offset += 40

    cv2.imshow('frame', frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()

avi_folder = "base/static/adminResourses/avi_video/"
output_folder = "base/static/adminResourses/output/"



# def avi_to_mp4():
#     # Iterate through all files in the AVI folder
#     for filename in os.listdir(avi_folder):
#         if filename.endswith(".avi"):
#             # Get the full path of the input and output files
#             input_path = os.path.join(avi_folder, filename)
#             output_name = os.path.splitext(filename)[0] + ".mp4"
#             output_path = os.path.join(output_folder, output_name)
#
#             # Convert AVI to MP4
#             clip = VideoFileClip(input_path)
#             clip.write_videofile(output_path)
#
#             print(f"Converted {filename} to {output_name}")


#
#
#
# ### cattle Count ###
#
#
# import sys
# import os
# import cv2
# import math
# import numpy as np
# from ultralytics import YOLO
# import cvzone
#
# BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
# sys.path.insert(0, BASE_DIR)
#
# from base.service.sort.sort import Sort
#
# video_path = os.path.join(BASE_DIR, "base/static/adminResources/input/4.mp4")
# cap = cv2.VideoCapture(video_path)
#
# model = YOLO("model/yolov8n.pt")
#
# class_file = "model/classes.txt"
# with open(class_file, 'r') as f:
#     classnames = f.read().splitlines()
#
# tracker = Sort(max_age=30, min_hits=3)
#
# ret, frame = cap.read()
# if not ret:
#     print("Error: Unable to read video file.")
#     sys.exit(1)
#
# counter = set()
# seen_ids = {}
# id_lost_tracker = {}
# specific_classes = [15, 16, 17, 18, 19]
#
# while True:
#     ret, frame = cap.read()
#     if not ret:
#         cap = cv2.VideoCapture(video_path)
#         continue
#
#     detections = np.empty((0, 5))
#     result = model(frame, stream=True)
#
#     for info in result:
#         boxes = info.boxes
#         for box in boxes:
#             x1, y1, x2, y2 = box.xyxy[0]
#             conf = box.conf[0]
#             classindex = box.cls[0]
#
#             conf = math.ceil(conf * 100)
#             classindex = int(classindex)
#
#             if classindex in specific_classes and conf > 60:
#                 x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
#                 new_detections = np.array([x1, y1, x2, y2, conf])
#                 detections = np.vstack((detections, new_detections))
#
#     track_result = tracker.update(detections)
#     current_ids = set()
#
#     for results in track_result:
#         x1, y1, x2, y2, id = results
#         x1, y1, x2, y2, id = int(x1), int(y1), int(x2), int(y2), int(id)
#
#         current_ids.add(id)
#
#         cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 3)
#         cvzone.putTextRect(frame, f'{id}', [x1 + 8, y1 - 12], thickness=2, scale=1.5)
#
#         if id not in counter:
#             if seen_ids.get(id, 0) > 3:
#                 counter.add(id)
#             seen_ids[id] = seen_ids.get(id, 0) + 1
#
#     lost_ids = set(seen_ids.keys()) - current_ids
#     for lost_id in lost_ids:
#         id_lost_tracker[lost_id] = id_lost_tracker.get(lost_id, 0) + 1
#         if id_lost_tracker[lost_id] > 10:
#             seen_ids.pop(lost_id, None)
#             id_lost_tracker.pop(lost_id, None)
#
#     for present_id in current_ids:
#         id_lost_tracker.pop(present_id, None)
#
#     cvzone.putTextRect(frame, f'Total Count = {len(counter)}', [290, 34], thickness=4, scale=2.3, border=2)
#
#     cv2.imshow('frame', frame)
#
#     if cv2.waitKey(1) & 0xFF == ord('q'):
#         break
#
# cap.release()
# cv2.destroyAllWindows()

import os

from charset_normalizer import detect
from flask import render_template, request, redirect, url_for, jsonify
from flask_executor import Executor
from werkzeug.utils import secure_filename

from base import app

executor = Executor(app)

from base.com.dao.area_dao import AreaDAO
from base.com.dao.camera_dao import CameraDAO
from base.com.dao.crossroad_dao import CrossRoadDAO
from base.com.dao.detection_dao import DetectionDAO
from base.com.dao.video_dao import VideoDAO
from base.com.vo.detection_vo import DetectionVO
from base.com.vo.video_vo import VideoVO
from base.service_d import detect

VIDEO_FOLDER = 'base/static/adminResources/videos/input/'
app.config['VIDEO_FOLDER'] = VIDEO_FOLDER

OUTPUT_VIDEO_FOLDER = 'base/static/adminResources/videos/output/'
app.config['OUTPUT_VIDEO_FOLDER'] = OUTPUT_VIDEO_FOLDER

AVI_VIDEO_FOLDER = 'base/static/adminResources/videos/avi/'
app.config['AVI_VIDEO_FOLDER'] = AVI_VIDEO_FOLDER

video_filename = None
video_name = None


@app.route('/admin/load_ajax_camera')
def admin_load_ajax_camera():
    try:
        crossroad_id = int(request.args.get('crossroad_id'))
        response_message = []

        crossroad_dao_obj = CrossRoadDAO()
        data = crossroad_dao_obj.ajax_camera_list()

        for camera in data:
            if camera.camera_crossroad_id == crossroad_id:
                response_message.append({
                    "camera_id": camera.camera_id,
                    "camera_name": camera.camera_name
                })

        return jsonify(response_message)
    except:
        return jsonify([])

@app.route("/admin/insert_video", methods=['GET', 'POST'])
def insert_video():
    area_id = request.form.get('area_id')
    crossroad_id = request.form.get('crossroad_id')
    camera_id = request.form.get('camera_id')

    video_file = request.files.get('video_name')

    video_name = secure_filename(video_file.filename)
    video_path = app.config['VIDEO_FOLDER']
    full_video_path = os.path.join(video_path, video_name)

    video_file.save(full_video_path)

    video_vo = VideoVO()
    video_vo.video_area_id = int(area_id)
    video_vo.video_crossroad_id = int(crossroad_id)
    video_vo.video_camera_id = int(camera_id)
    video_vo.video_name = video_name
    video_vo.video_path = video_path.replace("base", "..")

    video_dao = VideoDAO()
    video_dao.insert_video(video_vo)

    video_id = video_vo.video_id

    executor.submit(
        video,
        video_id,
        full_video_path,
        video_name
    )

    return redirect(url_for('admin_view_video'))


def video(video_id, video_filename, video_name):
    with app.app_context():
        ai = detect.ai(video_filename, video_name)
        avi = detect.avi_to_mp4()

        bicycle = ai[0].get('bicycle', 0)
        car = ai[0].get('car', 0)
        motorcycle = ai[0].get('motorcycle', 0)
        bus = ai[0].get('bus', 0)
        truck = ai[0].get('truck', 0)

        output = ai[1]
        outputavi_video_path, outputavi_video_name = os.path.split(output)
        output_folder_path, output_video_name = os.path.split(avi)

        detection_vo = DetectionVO()
        detection_vo.car_count = car
        detection_vo.truck_count = truck
        detection_vo.bus_count = bus
        detection_vo.bicycle_count = bicycle
        detection_vo.motorcycle_count = motorcycle
        detection_vo.output_video_path = output_folder_path
        detection_vo.output_video_name = output_video_name
        detection_vo.avi_video_path = outputavi_video_path
        detection_vo.avi_video_name = outputavi_video_name
        detection_vo.detection_video_id = video_id

        DetectionDAO().insert_detect(detection_vo)


@app.route("/admin/view_video")
def admin_view_video():
    video_dao = VideoDAO()
    video_vo_list = video_dao.view_video()

    area_data = AreaDAO().view_area()
    crossroad_data = CrossRoadDAO().view_crossroad()
    camera_data = CameraDAO().view_camera()

    count_vehicle = video_dao.get_total_vehicles_by_video_id()

    return render_template(
        'admin/viewVideo.html',
        video_vo_list=video_vo_list,
        area_data=area_data,
        crossroad_data=crossroad_data,
        camera_data=camera_data,
        count_vehicle=count_vehicle
    )


@app.route("/admin/video_info")
def admin_info_video():
    video_id = int(request.args.get('video_id'))

    video_vo = VideoVO(video_id=video_id)
    video_dao = VideoDAO()
    info_data = video_dao.video_info(video_vo)

    if not info_data:
        return jsonify({"error": "Video not found"}), 404

    area_data = AreaDAO().get_area_name(info_data.get("video_area_id"))
    area_name = area_data[0] if isinstance(area_data, list) else area_data

    crossroad_data = CrossRoadDAO().get_crossroad_name(info_data.get("video_crossroad_id"))
    crossroad_name = crossroad_data[0] if isinstance(crossroad_data, list) else crossroad_data

    camera_data = CameraDAO().get_camera_name(info_data.get("video_camera_id"))
    camera_name = camera_data[0] if isinstance(camera_data, list) else camera_data

    video_filename = info_data["video_name"]

    detection_list = DetectionDAO().detection_info(video_vo)
    detection = detection_list[0] if detection_list else {}

    info_data.update({
        "video_path": f"/static/adminResources/videos/input/{video_filename}",
        "file_type": os.path.splitext(video_filename)[1][1:],
        "area_name": area_name,
        "crossroad_name": crossroad_name,
        "camera_name": camera_name,
        "car_count": detection.get("car_count", 0),
        "bus_count": detection.get("bus_count", 0),
        "motorcycle_count": detection.get("motorcycle_count", 0),
        "truck_count": detection.get("truck_count", 0),
        "bicycle_count": detection.get("bicycle_count", 0),
        "output_video_path": f"/static/adminResources/videos/output/{detection.get('output_video_name', '')}",
        "avi_video_path": f"/static/adminResources/videos/output/{detection.get('avi_video_name', '')}"
    })

    return jsonify(info_data)


@app.route('/admin/delete_video', methods=['GET', 'POST'])
def admin_delete_video():
    video_id = request.args.get('video_id')

    video_vo = VideoDAO().delete_video(video_id)
    video_name = video_vo.video_name

    for folder in [VIDEO_FOLDER, OUTPUT_VIDEO_FOLDER, AVI_VIDEO_FOLDER]:
        file_path = os.path.join(folder, video_name)
        if os.path.exists(file_path):
            os.remove(file_path)

    return redirect(url_for('admin_view_video'))


@app.route('/admin/get_crossroads_with_filter')
def get_crossroads_with_filter():
    area_id = request.args.get('area_id')
    crossroads = CrossRoadDAO().get_crossroads_with_filter(area_id)
    return jsonify([{
        "crossroad_id": c.crossroad_id,
        "crossroad_name": c.crossroad_name
    } for c in crossroads])


@app.route('/admin/get_cameras_with_filter')
def get_cameras_with_filter():
    crossroad_id = request.args.get('crossroad_id')
    cameras = CameraDAO().get_cameras_with_filter(crossroad_id)
    return jsonify([{
        "camera_id": c.camera_id,
        "camera_name": c.camera_name
    } for c in cameras])


@app.route('/admin/view_detection', methods=['GET', 'POST'])
def admin_view_detection():
    detection_vo_list = DetectionDAO().view_detection()
    return render_template('admin/viewArea.html', detection_vo_list=detection_vo_list)


# @app.route("/admin/insert_video", methods=['GET', 'POST'])
# def insert_video():
#     area_id = request.form.get('area_id')
#     crossroad_id = request.form.get('crossroad_id')
#     camera_id = request.form.get('camera_id')
#
#     video_file = request.files.get('video_name')
#
#     global video_name
#     video_name = secure_filename(video_file.filename)
#     video_path = app.config['VIDEO_FOLDER']
#     video_file.save(os.path.join(video_path, video_name))
#
#     global video_filename
#     video_filename = os.path.join(video_path, video_name)
#
#     video_dao = VideoDAO()
#     video_vo = VideoVO()
#
#     video_vo.video_area_id = int(area_id)
#     video_vo.video_crossroad_id = int(crossroad_id)
#     video_vo.video_camera_id = int(camera_id)
#     video_vo.video_name = video_name
#     video_vo.video_path = video_path.replace("base", "..")
#
#     video_dao.insert_video(video_vo)
#     video_id = video_vo.video_id
#
#     executor.submit(video, video_id)
#
#     return redirect(url_for('admin_view_video'))


# def video(video_id, video_filename, video_name):
#     with app.app_context():
#         ai = detect.ai(video_filename, video_name)
#         avi = detect.avi_to_mp4()
#
#         bicycle = ai[0].get('bicycle', 0)
#         car = ai[0].get('car', 0)
#         motorcycle = ai[0].get('motorcycle', 0)
#         bus = ai[0].get('bus', 0)
#         truck = ai[0].get('truck', 0)
#
#         output = ai[1]
#         outputavi_video_path, outputavi_video_name = os.path.split(output)
#         output_folder_path, output_video_name = os.path.split(avi)
#
#         detection_vo = DetectionVO()
#         detection_vo.car_count = car
#         detection_vo.truck_count = truck
#         detection_vo.bus_count = bus
#         detection_vo.bicycle_count = bicycle
#         detection_vo.motorcycle_count = motorcycle
#         detection_vo.output_video_path = output_folder_path
#         detection_vo.output_video_name = output_video_name
#         detection_vo.avi_video_path = outputavi_video_path
#         detection_vo.avi_video_name = outputavi_video_name
#         detection_vo.detection_video_id = video_id
#
#         DetectionDAO().insert_detect(detection_vo)
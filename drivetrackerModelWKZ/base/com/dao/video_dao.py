from flask import jsonify

from base import db
from base.com.vo.area_vo import AreaVO
from base.com.vo.camera_vo import CameraVO
from base.com.vo.crossroad_vo import CrossRoadVO
from base.com.vo.detection_vo import DetectionVO
from base.com.vo.video_vo import VideoVO


class VideoDAO:
    def insert_video(self, video_vo=VideoVO):
        db.session.add(video_vo)
        db.session.commit()

    def view_video(self):
        video_vo_list = db.session.query(AreaVO, CrossRoadVO, CameraVO, VideoVO).filter(
            AreaVO.area_id == VideoVO.video_area_id).filter(
            CrossRoadVO.crossroad_id == VideoVO.video_crossroad_id).filter(
            CameraVO.camera_id == VideoVO.video_camera_id).all()
        return video_vo_list

    # def view_video_ajax(self):
    #     videos = db.session.query(VideoVO).all()  # or appropriate query
    #     return videos  # Return an empty list if no videos are found

    def video_info(self, video_vo=VideoVO):
        print("........dao")
        video_record = VideoVO.query.filter_by(video_id=video_vo.video_id).one_or_none()
        if video_record:
            return video_record.as_dict()  # Convert to dictionary
        return None

    def delete_video(self, video_id):
        video_vo_list = VideoVO.query.get(video_id)
        print(video_vo_list)
        db.session.delete(video_vo_list)
        db.session.commit()
        return video_vo_list

    def count_file(self):
        video_count = VideoVO.query.count()
        return video_count

    def get_total_vehicles_by_video_id(self):
        result = db.session.query(
            db.func.coalesce(db.func.sum(DetectionVO.car_count), 0).label('car'),
            db.func.coalesce(db.func.sum(DetectionVO.bus_count), 0).label('bus'),
            db.func.coalesce(db.func.sum(DetectionVO.motorcycle_count), 0).label('motorcycle'),
            db.func.coalesce(db.func.sum(DetectionVO.truck_count), 0).label('truck'),
            db.func.coalesce(db.func.sum(DetectionVO.bicycle_count), 0).label('bicycle')
        ).filter(DetectionVO.detection_video_id == VideoVO.video_id).first()

        if result:
            total = result.car + result.bus + result.motorcycle + result.truck + result.bicycle
            return jsonify(total)


    def update_status(self, video_id, status):
        video = VideoVO.query.get(video_id)
        video.status = status
        db.session.commit()

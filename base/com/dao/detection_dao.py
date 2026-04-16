from base import db

from base.com.vo.detection_vo import DetectionVO


class DetectionDAO():
    def insert_detect(self, detection_vo):
        db.session.add(detection_vo)
        db.session.commit()

    def view_detection(self):
        detection_vo_list = DetectionVO.query.all()
        return detection_vo_list

    def detection_info(self, detection_vo=DetectionVO):
        print("........dao")
        detection_record = DetectionVO.query.filter_by(detection_id=detection_vo.detection_id).one_or_none()

        if detection_record:
            return detection_record.as_dict()  # Convert to dictionary
        return None
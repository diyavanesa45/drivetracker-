from base import app
from base.com.vo.area_vo import AreaVO


class HomeDAO:
    def area_count(self):
        area_vo_list = AreaVO.query.count()
        return area_vo_list
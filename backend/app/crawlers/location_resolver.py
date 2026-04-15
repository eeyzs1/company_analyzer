import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)

PROVINCE_CITY_MAP = {
    "北京": {"province": "北京市", "code": "bj"},
    "天津": {"province": "天津市", "code": "tj"},
    "上海": {"province": "上海市", "code": "sh"},
    "重庆": {"province": "重庆市", "code": "cq"},
    "河北": {"province": "河北省", "code": "he"},
    "山西": {"province": "山西省", "code": "sx"},
    "辽宁": {"province": "辽宁省", "code": "ln"},
    "吉林": {"province": "吉林省", "code": "jl"},
    "黑龙江": {"province": "黑龙江省", "code": "hlj"},
    "江苏": {"province": "江苏省", "code": "js"},
    "浙江": {"province": "浙江省", "code": "zj"},
    "安徽": {"province": "安徽省", "code": "ah"},
    "福建": {"province": "福建省", "code": "fj"},
    "江西": {"province": "江西省", "code": "jx"},
    "山东": {"province": "山东省", "code": "sd"},
    "河南": {"province": "河南省", "code": "ha"},
    "湖北": {"province": "湖北省", "code": "hb"},
    "湖南": {"province": "湖南省", "code": "hn"},
    "广东": {"province": "广东省", "code": "gd"},
    "海南": {"province": "海南省", "code": "hi"},
    "四川": {"province": "四川省", "code": "sc"},
    "贵州": {"province": "贵州省", "code": "gz"},
    "云南": {"province": "云南省", "code": "yn"},
    "陕西": {"province": "陕西省", "code": "sn"},
    "甘肃": {"province": "甘肃省", "code": "gs"},
    "青海": {"province": "青海省", "code": "qh"},
    "台湾": {"province": "台湾省", "code": "tw"},
    "内蒙古": {"province": "内蒙古自治区", "code": "nm"},
    "广西": {"province": "广西壮族自治区", "code": "gx"},
    "西藏": {"province": "西藏自治区", "code": "xz"},
    "宁夏": {"province": "宁夏回族自治区", "code": "nx"},
    "新疆": {"province": "新疆维吾尔自治区", "code": "xj"},
    "香港": {"province": "香港特别行政区", "code": "hk"},
    "澳门": {"province": "澳门特别行政区", "code": "mo"},
}

CITY_PROVINCE_MAP = {
    "深圳": "广东", "广州": "广东", "东莞": "广东", "佛山": "广东",
    "珠海": "广东", "惠州": "广东", "中山": "广东", "汕头": "广东",
    "南京": "江苏", "苏州": "江苏", "无锡": "江苏", "常州": "江苏",
    "南通": "江苏", "徐州": "江苏", "扬州": "江苏", "盐城": "江苏",
    "杭州": "浙江", "宁波": "浙江", "温州": "浙江", "嘉兴": "浙江",
    "绍兴": "浙江", "金华": "浙江", "台州": "浙江", "湖州": "浙江",
    "成都": "四川", "绵阳": "四川", "德阳": "四川", "宜宾": "四川",
    "武汉": "湖北", "宜昌": "湖北", "襄阳": "湖北",
    "长沙": "湖南", "株洲": "湖南", "湘潭": "湖南",
    "济南": "山东", "青岛": "山东", "烟台": "山东", "潍坊": "山东",
    "临沂": "山东", "济宁": "山东", "淄博": "山东", "威海": "山东",
    "滨州": "山东", "德州": "山东", "泰安": "山东",
    "郑州": "河南", "洛阳": "河南", "开封": "河南",
    "西安": "陕西", "咸阳": "陕西",
    "福州": "福建", "厦门": "福建", "泉州": "福建",
    "合肥": "安徽", "芜湖": "安徽",
    "南昌": "江西", "九江": "江西",
    "沈阳": "辽宁", "大连": "辽宁", "鞍山": "辽宁",
    "长春": "吉林", "吉林": "吉林",
    "哈尔滨": "黑龙江", "大庆": "黑龙江",
    "石家庄": "河北", "唐山": "河北", "保定": "河北",
    "太原": "山西", "大同": "山西",
    "南宁": "广西", "柳州": "广西",
    "昆明": "云南", "大理": "云南",
    "贵阳": "贵州",
    "兰州": "甘肃",
    "海口": "海南", "三亚": "海南",
    "呼和浩特": "内蒙古", "包头": "内蒙古", "鄂尔多斯": "内蒙古",
    "银川": "宁夏",
    "西宁": "青海",
    "拉萨": "西藏",
    "乌鲁木齐": "新疆",
}

MUNICIPALITIES = {"北京", "上海", "天津", "重庆"}


class LocationResolver:
    def resolve(self, company_name: str) -> dict:
        result = self._resolve_from_name(company_name)
        if result:
            logger.info(f"Resolved location for '{company_name}': {result}")
        else:
            logger.warning(f"Could not resolve location for '{company_name}'")
            result = {"province": None, "city": None, "code": None}
        return result

    def _resolve_from_name(self, company_name: str) -> Optional[dict]:
        for city_name, province_name in CITY_PROVINCE_MAP.items():
            pattern = rf'^[(（]?{re.escape(city_name)}[市省县区]?'
            if re.search(pattern, company_name):
                province_info = PROVINCE_CITY_MAP.get(province_name, {})
                return {
                    "province": province_info.get("province", province_name),
                    "city": city_name + "市",
                    "code": province_info.get("code"),
                }

        for municipality in MUNICIPALITIES:
            if municipality in company_name:
                info = PROVINCE_CITY_MAP.get(municipality, {})
                return {
                    "province": info.get("province", municipality + "市"),
                    "city": municipality + "市",
                    "code": info.get("code"),
                }

        for province_name, info in PROVINCE_CITY_MAP.items():
            if province_name in company_name:
                return {
                    "province": info["province"],
                    "city": None,
                    "code": info["code"],
                }

        for city_name, province_name in CITY_PROVINCE_MAP.items():
            if city_name in company_name:
                province_info = PROVINCE_CITY_MAP.get(province_name, {})
                return {
                    "province": province_info.get("province", province_name),
                    "city": city_name + "市",
                    "code": province_info.get("code"),
                }

        return None

    def resolve_with_subsidiares(self, company_name: str, subsidiary_names: list[str] = None) -> list[dict]:
        locations = []
        main_location = self.resolve(company_name)
        if main_location.get("province"):
            locations.append(main_location)

        if subsidiary_names:
            seen_provinces = {main_location.get("province")} if main_location.get("province") else set()
            for sub_name in subsidiary_names:
                sub_location = self.resolve(sub_name)
                if sub_location.get("province") and sub_location["province"] not in seen_provinces:
                    locations.append(sub_location)
                    seen_provinces.add(sub_location["province"])

        return locations

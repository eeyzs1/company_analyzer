import logging
from typing import Optional
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class PlatformConfig:
    province: str
    code: str
    platform_name: str
    platform_url: str
    api_base: str
    auth_type: str
    query_type: str
    api_path: str = ""
    app_id: Optional[str] = None
    interface_id: Optional[str] = None
    supported_cities: list[str] = field(default_factory=list)
    notes: str = ""


PLATFORM_REGISTRY: dict[str, PlatformConfig] = {
    "bj": PlatformConfig(
        province="北京市",
        code="bj",
        platform_name="北京市公共数据开放平台",
        platform_url="https://data.beijing.gov.cn",
        api_base="https://data.beijing.gov.cn/cms/web/bjdata/api",
        auth_type="key",
        query_type="file_download",
        notes="提供企业登记注册基本信息文件下载，需在用户中心获取唯一标识码",
    ),
    "sh": PlatformConfig(
        province="上海市",
        code="sh",
        platform_name="上海市公共数据开放平台",
        platform_url="https://data.sh.gov.cn",
        api_base="https://data.sh.gov.cn/api",
        auth_type="token",
        query_type="search",
        notes="支持企业名称查询，需注册并申请接口",
    ),
    "gd": PlatformConfig(
        province="广东省",
        code="gd",
        platform_name="广东省公共数据开放平台",
        platform_url="https://data.gd.gov.cn",
        api_base="https://data.gd.gov.cn/gateway/api",
        auth_type="hmac",
        query_type="search",
        supported_cities=["深圳", "广州", "东莞", "佛山", "珠海", "惠州", "中山", "汕头"],
        notes="深圳有独立平台 opendata.sz.gov.cn，支持按企业名称查询",
    ),
    "zj": PlatformConfig(
        province="浙江省",
        code="zj",
        platform_name="浙江省公共数据开放平台",
        platform_url="https://data.zj.gov.cn",
        api_base="https://data.zjzwfw.gov.cn/interface/gateway.do",
        auth_type="sign",
        query_type="search",
        app_id="zj",
        supported_cities=["杭州", "宁波", "温州", "嘉兴", "绍兴", "金华", "台州", "湖州"],
        notes="统一网关接口，需创建应用获取app_id和app_secret，金华等市有子平台",
    ),
    "sd": PlatformConfig(
        province="山东省",
        code="sd",
        platform_name="山东公共数据开放网",
        platform_url="https://data.sd.gov.cn",
        api_base="https://data.sd.gov.cn/gateway/api",
        auth_type="hmac",
        query_type="search",
        supported_cities=["济南", "青岛", "烟台", "潍坊", "临沂", "济宁", "淄博", "威海", "滨州", "德州", "泰安"],
        notes="各市有子平台（如烟台data.yantai.gov.cn），支持企业名称查询",
    ),
    "js": PlatformConfig(
        province="江苏省",
        code="js",
        platform_name="江苏省公共数据开放平台",
        platform_url="https://data.js.gov.cn",
        api_base="https://data.js.gov.cn/api",
        auth_type="token",
        query_type="search",
        supported_cities=["南京", "苏州", "无锡", "常州", "南通", "徐州", "扬州", "盐城"],
        notes="需注册并申请接口",
    ),
    "ln": PlatformConfig(
        province="辽宁省",
        code="ln",
        platform_name="辽宁省公共数据开放平台",
        platform_url="https://data.ln.gov.cn",
        api_base="https://data.ln.gov.cn/gateway/api",
        auth_type="hmac",
        query_type="search",
        supported_cities=["沈阳", "大连", "鞍山"],
        interface_id="scztzrytcqyjbxxsj",
        notes="有条件开放，市场主体准入与退出企业基本信息接口",
    ),
    "sc": PlatformConfig(
        province="四川省",
        code="sc",
        platform_name="四川省公共数据开放平台",
        platform_url="https://data.sc.gov.cn",
        api_base="https://data.sc.gov.cn/api",
        auth_type="token",
        query_type="search",
        supported_cities=["成都", "绵阳", "德阳", "宜宾"],
        notes="需注册并申请接口",
    ),
    "hb": PlatformConfig(
        province="湖北省",
        code="hb",
        platform_name="湖北省公共数据开放平台",
        platform_url="https://data.hubei.gov.cn",
        api_base="https://data.hubei.gov.cn/api",
        auth_type="token",
        query_type="search",
        supported_cities=["武汉", "宜昌", "襄阳"],
        notes="武汉有独立平台 data.wuhan.gov.cn",
    ),
    "hn": PlatformConfig(
        province="湖南省",
        code="hn",
        platform_name="湖南省公共数据开放平台",
        platform_url="https://data.hunan.gov.cn",
        api_base="https://data.hunan.gov.cn/api",
        auth_type="token",
        query_type="search",
        supported_cities=["长沙", "株洲", "湘潭"],
        notes="需注册并申请接口",
    ),
    "ha": PlatformConfig(
        province="河南省",
        code="ha",
        platform_name="河南省公共数据开放平台",
        platform_url="https://data.henan.gov.cn",
        api_base="https://data.henan.gov.cn/api",
        auth_type="token",
        query_type="search",
        supported_cities=["郑州", "洛阳", "开封"],
        notes="需注册并申请接口",
    ),
    "fj": PlatformConfig(
        province="福建省",
        code="fj",
        platform_name="福建省公共数据开放平台",
        platform_url="https://data.fj.gov.cn",
        api_base="https://data.fj.gov.cn/api",
        auth_type="token",
        query_type="search",
        supported_cities=["福州", "厦门", "泉州"],
        notes="需注册并申请接口",
    ),
    "ah": PlatformConfig(
        province="安徽省",
        code="ah",
        platform_name="安徽省公共数据开放平台",
        platform_url="https://data.ah.gov.cn",
        api_base="https://data.ah.gov.cn/api",
        auth_type="token",
        query_type="search",
        supported_cities=["合肥", "芜湖"],
        notes="需注册并申请接口",
    ),
    "jx": PlatformConfig(
        province="江西省",
        code="jx",
        platform_name="江西省公共数据开放平台",
        platform_url="https://data.jiangxi.gov.cn",
        api_base="https://data.jiangxi.gov.cn/api",
        auth_type="token",
        query_type="search",
        supported_cities=["南昌", "九江"],
        notes="需注册并申请接口",
    ),
    "he": PlatformConfig(
        province="河北省",
        code="he",
        platform_name="河北省公共数据开放平台",
        platform_url="https://data.hebei.gov.cn",
        api_base="https://data.hebei.gov.cn/api",
        auth_type="token",
        query_type="search",
        supported_cities=["石家庄", "唐山", "保定"],
        notes="需注册并申请接口",
    ),
    "sx": PlatformConfig(
        province="山西省",
        code="sx",
        platform_name="山西省公共数据开放平台",
        platform_url="https://data.shanxi.gov.cn",
        api_base="https://data.shanxi.gov.cn/api",
        auth_type="token",
        query_type="search",
        supported_cities=["太原", "大同"],
        notes="需注册并申请接口",
    ),
    "sn": PlatformConfig(
        province="陕西省",
        code="sn",
        platform_name="陕西省公共数据开放平台",
        platform_url="https://data.shaanxi.gov.cn",
        api_base="https://data.shaanxi.gov.cn/api",
        auth_type="token",
        query_type="search",
        supported_cities=["西安", "咸阳"],
        notes="需注册并申请接口",
    ),
    "gx": PlatformConfig(
        province="广西壮族自治区",
        code="gx",
        platform_name="广西公共数据开放平台",
        platform_url="https://data.gxzf.gov.cn",
        api_base="https://data.gxzf.gov.cn/api",
        auth_type="token",
        query_type="search",
        supported_cities=["南宁", "柳州"],
        notes="需注册并申请接口",
    ),
    "yn": PlatformConfig(
        province="云南省",
        code="yn",
        platform_name="云南省公共数据开放平台",
        platform_url="https://data.yn.gov.cn",
        api_base="https://data.yn.gov.cn/api",
        auth_type="token",
        query_type="search",
        supported_cities=["昆明"],
        notes="需注册并申请接口",
    ),
    "gz": PlatformConfig(
        province="贵州省",
        code="gz",
        platform_name="贵州省公共数据开放平台",
        platform_url="https://data.guizhou.gov.cn",
        api_base="https://data.guizhou.gov.cn/api",
        auth_type="token",
        query_type="search",
        supported_cities=["贵阳"],
        notes="需注册并申请接口",
    ),
    "cq": PlatformConfig(
        province="重庆市",
        code="cq",
        platform_name="重庆市公共数据开放平台",
        platform_url="https://data.cq.gov.cn",
        api_base="https://data.cq.gov.cn/api",
        auth_type="token",
        query_type="search",
        notes="需注册并申请接口",
    ),
    "tj": PlatformConfig(
        province="天津市",
        code="tj",
        platform_name="天津市公共数据开放平台",
        platform_url="https://data.tj.gov.cn",
        api_base="https://data.tj.gov.cn/api",
        auth_type="token",
        query_type="search",
        notes="需注册并申请接口",
    ),
    "jl": PlatformConfig(
        province="吉林省",
        code="jl",
        platform_name="吉林省公共数据开放平台",
        platform_url="https://data.jl.gov.cn",
        api_base="https://data.jl.gov.cn/api",
        auth_type="token",
        query_type="search",
        supported_cities=["长春", "吉林"],
        notes="需注册并申请接口",
    ),
    "hlj": PlatformConfig(
        province="黑龙江省",
        code="hlj",
        platform_name="黑龙江省公共数据开放平台",
        platform_url="https://data.hlj.gov.cn",
        api_base="https://data.hlj.gov.cn/api",
        auth_type="token",
        query_type="search",
        supported_cities=["哈尔滨", "大庆"],
        notes="需注册并申请接口",
    ),
}

CITY_SUB_PLATFORMS: dict[str, PlatformConfig] = {
    "深圳市": PlatformConfig(
        province="广东省",
        code="gd_sz",
        platform_name="深圳市政府数据开放平台",
        platform_url="https://opendata.sz.gov.cn",
        api_base="https://opendata.sz.gov.cn/api",
        auth_type="appkey",
        query_type="paginated",
        api_path="/1/service.xhtml",
        notes="商事主体基本信息接口，全量分页返回，需申请appKey和接口ID，接口地址格式: /api/{接口ID}/1/service.xhtml",
    ),
    "武汉市": PlatformConfig(
        province="湖北省",
        code="hb_wh",
        platform_name="武汉市公共数据开放平台",
        platform_url="https://data.wuhan.gov.cn",
        api_base="https://rio.wuhan.gov.cn/ebus/kftp/v1/service",
        auth_type="token",
        query_type="search",
        notes="需注册并订阅接口",
    ),
    "温州市": PlatformConfig(
        province="浙江省",
        code="zj_wz",
        platform_name="温州市公共数据开放平台",
        platform_url="https://data.wenzhou.gov.cn",
        api_base="https://data.wenzhou.gov.cn/jdop_front",
        auth_type="sign",
        query_type="search",
        notes="浙江省统一网关体系，需创建应用",
    ),
    "金华市": PlatformConfig(
        province="浙江省",
        code="zj_jh",
        platform_name="金华市公共数据开放平台",
        platform_url="https://open.data.jinhua.gov.cn",
        api_base="https://data.zjzwfw.gov.cn/interface/gateway.do",
        auth_type="sign",
        query_type="search",
        app_id="jinhua",
        notes="浙江省统一网关，app_id为jinhua",
    ),
    "烟台市": PlatformConfig(
        province="山东省",
        code="sd_yt",
        platform_name="烟台市公共数据开放网",
        platform_url="http://data.yantai.gov.cn",
        api_base="http://data.yantai.gov.cn/gateway/api",
        auth_type="hmac",
        query_type="search",
        api_path="/1/qynbxx",
        notes="企业年报信息查询，HMAC-SHA256签名认证",
    ),
    "潍坊市": PlatformConfig(
        province="山东省",
        code="sd_wf",
        platform_name="潍坊市公共数据开放网",
        platform_url="http://data.weifang.gov.cn",
        api_base="http://data.weifang.gov.cn/gateway/api",
        auth_type="hmac",
        query_type="search",
        api_path="/1/gjqymccxtyshxydm",
        notes="企业基本信息按名称或统一社会信用代码查询",
    ),
    "日照市": PlatformConfig(
        province="山东省",
        code="sd_rz",
        platform_name="日照市公共数据开放网",
        platform_url="http://rzdata.sd.gov.cn/rizhao",
        api_base="http://rzdata.sd.gov.cn/gateway/api",
        auth_type="hmac",
        query_type="search",
        api_path="/1/rz/yqydgjqymccxqyxx",
        notes="一企一档按企业名称查询",
    ),
    "济宁市": PlatformConfig(
        province="山东省",
        code="sd_jn",
        platform_name="济宁市公共数据开放网",
        platform_url="http://jindata.sd.gov.cn/jining",
        api_base="http://jindata.sd.gov.cn/gateway/api",
        auth_type="hmac",
        query_type="search",
        api_path="/1/getCompanyInfo",
        notes="企业登记基本信息分页查询",
    ),
    "滨州市": PlatformConfig(
        province="山东省",
        code="sd_bz",
        platform_name="滨州市公共数据开放网",
        platform_url="https://data.sd.gov.cn/portal/api",
        api_base="https://data.sd.gov.cn/gateway/api",
        auth_type="hmac",
        query_type="search",
        api_path="/1/bzsqydjxx_cxfw",
        notes="企业登记基本信息查询服务",
    ),
    "台州市": PlatformConfig(
        province="浙江省",
        code="zj_tz",
        platform_name="台州市公共数据开放平台",
        platform_url="https://data.zjtz.gov.cn",
        api_base="https://data.zjzwfw.gov.cn/interface/gateway.do",
        auth_type="sign",
        query_type="search",
        notes="浙江省统一网关体系",
    ),
}


class DataPlatformRegistry:
    def get_platform(self, province_code: str, city: Optional[str] = None) -> Optional[PlatformConfig]:
        if city:
            city_platform = CITY_SUB_PLATFORMS.get(city)
            if city_platform:
                return city_platform

            for platform_key, platform in CITY_SUB_PLATFORMS.items():
                city_name = platform_key.replace("市", "")
                if city_name in (city or ""):
                    return platform

        return PLATFORM_REGISTRY.get(province_code)

    def get_all_platforms(self) -> dict[str, PlatformConfig]:
        all_platforms = {}
        all_platforms.update(PLATFORM_REGISTRY)
        all_platforms.update(CITY_SUB_PLATFORMS)
        return all_platforms

    def get_platforms_for_location(self, province_code: str, city: Optional[str] = None) -> list[PlatformConfig]:
        platforms = []

        if city:
            city_platform = CITY_SUB_PLATFORMS.get(city)
            if city_platform:
                platforms.append(city_platform)

        province_platform = PLATFORM_REGISTRY.get(province_code)
        if province_platform and (not platforms or platforms[0].code != province_platform.code):
            platforms.append(province_platform)

        return platforms

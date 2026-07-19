# -*- coding: utf-8 -*-
"""
按名称批量获取坐标（先百度失败再高德），写入 data/buildings_master.json
"""
import os, json, requests, time
from config import BAIDU_AK,GAODE_KEY

# ======= 配置 =======
CITY = "秦皇岛"                             # 可按需限定城市
SLEEP = 0.12                                # 轻限速

def file_path(filename: str) -> str:
    base_dir = os.path.dirname(os.path.dirname(__file__))
    return os.path.join(base_dir, filename)

MASTER_JSON = file_path("data/buildings_master.json")

# ======= 平台调用 =======
def baidu_geocode(name):
    url = "https://api.map.baidu.com/geocoding/v3/"
    params = {"ak": BAIDU_AK, "output": "json", "address": name, "city": CITY}
    try:
        r = requests.get(url, params=params, timeout=6).json()
        if r.get("status") == 0:
            loc = r["result"]["location"]
            return float(loc["lat"]), float(loc["lng"]), "百度"
    except Exception:
        pass
    return None

def gaode_geocode(name):
    url = "https://restapi.amap.com/v3/geocode/geo"
    params = {"key": GAODE_KEY, "address": name, "city": CITY}
    try:
        r = requests.get(url, params=params, timeout=6).json()
        if r.get("status") == "1" and r.get("geocodes"):
            lng, lat = map(float, r["geocodes"][0]["location"].split(","))
            # 高德 GCJ-02 → 百度 BD-09
            bd_lng, bd_lat = gcj02_to_bd09(lng, lat)
            return bd_lat, bd_lng, "高德(转BD)"
    except Exception:
        pass
    return None

# 坐标系转换：GCJ → BD
import math
def gcj02_to_bd09(lng, lat):
    z = math.sqrt(lng*lng + lat*lat) + 0.00002 * math.sin(lat * math.pi * 3000.0 / 180.0)
    theta = math.atan2(lat, lng) + 0.000003 * math.cos(lng * math.pi * 3000.0 / 180.0)
    bd_lng = z * math.cos(theta) + 0.0065
    bd_lat = z * math.sin(theta) + 0.006
    return bd_lng, bd_lat

# ======= 主逻辑 =======
def fetch_all(names):
    if os.path.exists(MASTER_JSON):
        with open(MASTER_JSON, "r", encoding="utf-8") as f:
            master = json.load(f)
    else:
        master = {}

    for name in names:
        if name in master and master[name].get("lat") and master[name].get("lng"):
            print(f"[跳过] 已存在：{name}")
            continue

        res = gaode_geocode(name)
        time.sleep(SLEEP)
        if not res:
            res = baidu_geocode(name)
            time.sleep(SLEEP)

        if res:
            lat, lng, src = res
            master[name] = {"lat": lat, "lng": lng, "source": src}
            print(f"[√] {name}  -> {lng:.6f},{lat:.6f}  ({src})")
        else:
            master[name] = {"lat": None, "lng": None, "source": "未识别"}
            print(f"[×] {name}  未识别")

    with open(MASTER_JSON, "w", encoding="utf-8") as f:
        json.dump(master, f, ensure_ascii=False, indent=2)
    print("✅ 已更新：", MASTER_JSON)

if __name__ == "__main__":
    # TODO: 在这里放要批量拉取的名称清单（示例）

    names = [
        "燕山大学西校区里仁教学楼",
        "燕山大学材料科学与工程学院",
        "燕山大学(西校区)-西大学生活动中心"
        "燕山大学-高压科学中心",
        "燕山大学-图文信息楼",
        "里仁实验楼",
        "燕山大学第三体育场",
        "校园警卫室",
        "燕大西区公寓-1A号楼",
        "燕大西区公寓-1B号楼",
        "燕大西区公寓-2A号楼",
        "燕大西区公寓-2B号楼",
        "燕大西区公寓-3A号楼",
        "燕大西区公寓-3B号楼",
        "燕大西区公寓-4A号楼",
        "燕大西区公寓-4B号楼",
        "燕大西区公寓-5A号楼",
        "燕大西区公寓-5B号楼",
        "燕大西区公寓-5号楼",
        "燕山大学(西校区)西校区公寓6B号楼",
        "燕山大学第六组团",
        "燕大西区公寓-7A号楼",
        "燕大西区公寓-7B号楼",
        "燕大西区公寓-8A号楼",
        "燕大西区公寓-8B号楼",
        "燕大西区公寓-9A号楼",
        "燕大西区公寓-B号楼",
        "燕大西区公寓-A号楼",
        "燕大西区公寓-10B号楼",
        "燕大西区公寓11-A号楼",
        "燕大西区公寓11-B号楼",
        "燕大西区公寓12-A号楼",
        "燕大西区公寓-12-B号楼",
        "燕山大学西校区十二组团",
        "燕山大学西校区留学生公寓13-B号楼",
        "燕山大学西校区教工公寓13-A号楼",
        "燕园餐厅",
        "燕山大学工程机器人研究所",
        "燕山大学西校区-电气A楼",
        "燕山大学西校区-电气B楼",
        "燕山大学电气D楼",
        "燕山大学(西校区)-电气工程学院",
        "燕山大学西校区西第三教学楼",
        "燕山大学-西第二教学楼",
        "燕山大学-西第一教学楼",
        "燕山大学-材料A楼",
        "亚稳材料制备技术与科学国家重点实验室",
        "燕山大学材料学院-C楼",
        "燕山大学先进结构材料中心",
        "燕山大学(西校区)-理学楼",
        "燕山大学-信息科学与工程学院（软件学院）",
        "燕山大学-理学院",
        "燕山大学-经济管理学院",
        "燕山大学西校区-西区第五教学楼",
        "燕山大学-艺术与设计学院",
        "燕山大学-继续教育学院",
        "河北省工业设计创新与发展研究中心",
        "燕山大学音乐厅",
        "燕山大学工业设计中心河北省工业设计中心",
        "燕山大学-西里西亚智能科学与工程学院",
        "燕山大学生命健康与智能医学学院",
        "燕山大学-国际教育学院",
        "燕山大学足球运动场",
        "燕山大学第四体育场",
        "燕大西校区食堂",
        "兴龙广缘(燕大西校区店)",
        "燕山大学医院(秦皇岛)",
        "新领域房地产经纪秦皇岛有限公司",
        "燕山大学西区第四教学楼",
        "燕山大学西里西亚学院"
    ]

    fetch_all(names)

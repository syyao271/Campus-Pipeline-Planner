# -*- coding: utf-8 -*-
"""
用高德修复 master.json 中“坐标重复”的建筑，并导出 master.txt
"""
import os, json, time, math, requests

def file_path(filename: str) -> str:
    base_dir = os.path.dirname(os.path.dirname(__file__))
    return os.path.join(base_dir, filename)

JSON_IN  = file_path("data/buildings_master.json")
JSON_OUT = file_path("data/buildings_master.json")   # 覆盖写回
TXT_OUT  = file_path("data/buildings_master.txt")

GAODE_KEY = "替换成你的高德Web服务Key"
CITY = "秦皇岛"
ROUND_N = 6
SLEEP = 0.12

# GCJ → BD
def gcj02_to_bd09(lng, lat):
    z = math.sqrt(lng*lng + lat*lat) + 0.00002 * math.sin(lat * math.pi * 3000.0 / 180.0)
    theta = math.atan2(lat, lng) + 0.000003 * math.cos(lng * math.pi * 3000.0 / 180.0)
    bd_lng = z * math.cos(theta) + 0.0065
    bd_lat = z * math.sin(theta) + 0.006
    return bd_lng, bd_lat

def gaode_geocode(name, city=CITY):
    url = "https://restapi.amap.com/v3/geocode/geo"
    params = {"key": GAODE_KEY, "address": name, "city": city}
    try:
        r = requests.get(url, params=params, timeout=6).json()
        if r.get("status") == "1" and r.get("geocodes"):
            lng, lat = map(float, r["geocodes"][0]["location"].split(","))
            return lng, lat
    except Exception:
        pass
    return None

def gaode_place_around(name, center_lng=119.533, center_lat=39.913, radius=2500, city=CITY):
    url = "https://restapi.amap.com/v5/place/around"
    params = {
        "key": GAODE_KEY,
        "keywords": name,
        "location": f"{center_lng},{center_lat}",
        "radius": radius,
        "city": city,
        "page_size": 10
    }
    try:
        r = requests.get(url, params=params, timeout=6).json()
        if r.get("status") == "1" and r.get("pois"):
            best, best_d = None, 1e18
            for p in r["pois"]:
                loc = p.get("location")
                if not loc:
                    continue
                lng, lat = map(float, loc.split(","))
                d = abs(lng - center_lng) + abs(lat - center_lat)
                if (name.lower() in (p.get("name","").lower())):
                    d *= 0.5
                if d < best_d:
                    best_d = d
                    best = (lng, lat)
            return best
    except Exception:
        pass
    return None

def load_master(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def save_master(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def export_txt(path, data_dict):
    rows = []
    for name, info in data_dict.items():
        try:
            lat = float(info["lat"]); lng = float(info["lng"])
        except Exception:
            continue
        rows.append((name, round(lng,6), round(lat,6)))
    rows.sort(key=lambda x: x[0])
    with open(path, "w", encoding="utf-8", newline="") as f:
        for name, lng, lat in rows:
            f.write(f"{name},{lng},{lat}\n")

def fix_duplicates():
    if not os.path.exists(JSON_IN):
        print("❌ 未找到：", JSON_IN); return

    master = load_master(JSON_IN)

    # 1) 收集重复
    coord2names = {}
    for name, info in master.items():
        try:
            key = (round(float(info["lat"]), ROUND_N), round(float(info["lng"]), ROUND_N))
        except Exception:
            continue
        coord2names.setdefault(key, []).append(name)

    dup_groups = {k:v for k,v in coord2names.items() if len(v)>=2}
    print(f"🔎 坐标重复组：{len(dup_groups)} 组")

    total_fixed = 0
    for _, names in dup_groups.items():
        # 第一条保留，其余尝试修复
        for name in names[1:]:
            gcj = gaode_geocode(name)
            time.sleep(SLEEP)
            if not gcj:
                gcj = gaode_place_around(name)
                time.sleep(SLEEP)
            if gcj:
                bd_lng, bd_lat = gcj02_to_bd09(*gcj)
                master[name]["lng"] = bd_lng
                master[name]["lat"]  = bd_lat
                total_fixed += 1
                print(f"✅ 替换：{name} -> {bd_lng:.6f},{bd_lat:.6f}")
            else:
                print(f"⚠️ 未找到更好的坐标：{name}")

    save_master(JSON_OUT, master)
    export_txt(TXT_OUT, master)
    print(f"\n🎉 完成：共替换 {total_fixed} 条；已写回 {JSON_OUT} 并导出 {TXT_OUT}")

if __name__ == "__main__":
    fix_duplicates()

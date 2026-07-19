import json
import math
import os.path

from src.graph_reader import file_path

# Haversine公式计算两点间球面距离
def calc_distance(lat1, lon1, lat2, lon2):
    R = 6371.0  # 地球半径 km
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2)**2
    c = 2 * math.asin(math.sqrt(a))
    return R * c

def build_map_from_buildings(buildings_file="data/buildings_picked.txt", map_file="data/map.txt"):
    # 读取地点与经纬度
    buildings = []
    input_file = file_path(buildings_file)
    output_file = file_path(map_file)

    if not os.path.exists(input_file):
        print(f"未找到输入文件：{input_file}")
        return

    with open(input_file, "r", encoding="utf-8") as f:
        for ln ,raw in enumerate(f,start = 1):
            line = raw.strip()
            if not line:
                continue
            # 格式：id,名称,经度,纬度
            obj = json.loads(line)
            name = str(obj.get("name","")).strip()
            lat = float(obj.get("lat"))
            lng = float(obj.get("lng"))
            id = obj.get("id")
            buildings.append({"id":id,"name":name,"lat":lat,"lng":lng})

    # 两两计算距离
    with open(output_file, "w", encoding="utf-8") as f:
        for i in range(len(buildings)):
            for j in range(i + 1, len(buildings)):
                name1, lat1, lon1 = buildings[i]["name"],buildings[i]["lat"],buildings[i]["lng"]
                name2, lat2, lon2 = buildings[j]["name"],buildings[j]["lat"],buildings[j]["lng"]
                d = calc_distance(lat1, lon1, lat2, lon2)
                f.write(f"{name1} {name2} {d:.2f}\n")
                print(f"{name1} <--> {name2} = {d:.2f} km")

    print(f"\n距离计算完成，结果已保存到 {output_file}")



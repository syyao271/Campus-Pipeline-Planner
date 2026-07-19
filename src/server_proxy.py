# -*- coding: utf-8 -*-
import os, math, json, threading
import re

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

from src.geo_to_map import build_map_from_buildings
from src.graph_reader import graph_reader_main, read_matrix_to_file
from src.prim import prim
from prim import kruskal

# ---------- 路径辅助：始终以“项目根”为基准 ----------
def file_path(filename: str) -> str:
    base_dir = os.path.dirname(os.path.dirname(__file__))  # 本文件位于 .../src/server_proxy.py
    return os.path.join(base_dir, filename)

MASTER_TXT = file_path("data/buildings_master.txt")     # 行格式：name, lng, lat
PICKED_TXT = file_path("data/buildings_picked.txt")     # JSON Lines：每行 {"id","name","lat","lng"}
RESULT_TXT = file_path("data/result.txt")

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}}, supports_credentials=True)

# ---------- 数据 ----------
BUILDINGS = {}             # name -> {"lat","lng"} （来自 master）
PICKED = []                # [{"id","name","lat","lng"}]
NEXT_ID = 1
LOCK = threading.Lock()

# ---------- 工具 ----------
def haversine(lat1, lng1, lat2, lng2):
    R = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lng2 - lng1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlmb/2)**2
    return 2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def load_master():
    """加载 data/buildings_master.txt 到内存（name, lng, lat）"""
    global BUILDINGS
    BUILDINGS = {}
    if not os.path.exists(MASTER_TXT):
        print("⚠️ 未找到 master.txt：", MASTER_TXT)
        return 0
    cnt = 0
    with open(MASTER_TXT, "r", encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            parts = s.rsplit(",", 2)      # name, lng, lat
            if len(parts) != 3:
                continue
            name, lng_s, lat_s = parts
            try:
                lat = float(lat_s); lng = float(lng_s)
            except ValueError:
                continue
            BUILDINGS[name] = {"lat": lat, "lng": lng}
            cnt += 1
    print(f"✅ 已载入 {cnt} 条建筑（来自 master.txt）")
    return cnt

def load_picked():
    """启动时读历史 picked（允许文件不存在）"""
    global PICKED, NEXT_ID
    PICKED = []
    if not os.path.exists(PICKED_TXT):
        NEXT_ID = 1
        return 0
    with open(PICKED_TXT, "r", encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s:
                continue
            try:
                o = json.loads(s)
                PICKED.append({
                    "id": int(o.get("id")) if "id" in o else None,
                    "name": o["name"], "lat": float(o["lat"]), "lng": float(o["lng"])
                })
            except Exception as e:
                print("跳过坏行：", s, e)
    # 规范 id
    for i, row in enumerate(PICKED, start=1):
        row["id"] = i
    NEXT_ID = len(PICKED) + 1
    return len(PICKED)

def append_picked(name, lat, lng):
    """去重后尾追加一条 picked 到文件与内存（lat 在前、lng 在后）"""
    global NEXT_ID
    lat = float(lat); lng = float(lng)

    # —— 去重：同名且坐标完全一致视为重复（标准坐标不会抖动） ——
    for row in PICKED:
        if row["name"] == name and abs(row["lat"] - lat) < 1e-10 and abs(row["lng"] - lng) < 1e-10:
            return row["id"], True  # 已存在

    row = {"id": NEXT_ID, "name": name, "lat": lat, "lng": lng}
    with LOCK:
        os.makedirs(os.path.dirname(PICKED_TXT), exist_ok=True)
        with open(PICKED_TXT, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        PICKED.append(row)
        NEXT_ID += 1
    return row["id"], False

def save_picked_all():
    with LOCK:
        os.makedirs(os.path.dirname(PICKED_TXT), exist_ok=True)
        with open(PICKED_TXT, "w", encoding="utf-8") as f:
            for row in PICKED:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

def parse_result_file(path):
    edges = []
    total_km = None
    line_re = re.compile(r'^\s*(.+?)\s*---\s*(.+?)\s*,\s*距离\s*=\s*([0-9.]+)')

    with open(path, 'r', encoding='utf-8') as f:
        for raw in f:
            s = raw.strip()
            if not s:
                continue
            m = line_re.match(s)
            if m:
                u_name = m.group(1).strip()
                v_name = m.group(2).strip()
                dist = float(m.group(3))
                edges.append({"u_name": u_name, "v_name": v_name, "dist_km": dist})
                continue
            if s.startswith("总管线长度"):
                num = re.findall(r'([0-9.]+)\s*km', s)
                if num:
                    total_km = float(num[0])
    return edges, total_km

def _name_to_pick(picked_list):
    """把当前 PICKED 做成 name -> row 的快速索引"""
    return {row["name"]: row for row in picked_list}
# ---------- 路由 ----------
@app.route("/health")
def health():
    return jsonify({
        "ok": True,
        "master_path": MASTER_TXT,
        "picked_path": PICKED_TXT,
        "master_count": len(BUILDINGS),
        "picked_count": len(PICKED)
    })

@app.route("/")
def index():
    # 从“项目根目录”返回 test.html —— 不依赖启动时的工作目录
    root_dir = os.path.dirname(file_path("test.html"))
    html_path = os.path.join(root_dir, "test.html")
    if not os.path.exists(html_path):
        return f"test.html 不存在：{html_path}", 500
    print("➡️ 发送 test.html 来自：", html_path)
    return send_from_directory(root_dir, "test.html")

@app.route("/reload")
def reload_master():
    n = load_master()
    return jsonify({"reloaded": n})

@app.route("/get_buildings")
def get_buildings():
    data = [{"name": n, "lat": v["lat"], "lng": v["lng"]} for n, v in BUILDINGS.items()]
    return jsonify(data)

@app.route("/local_geocode")
def local_geocode():
    """
    最近点识别（80m 阈值）。
    ✅ 命中时返回：name、distance 以及『master里的标准 lat/lng』；
    未命中：返回 name='未知建筑'、distance、lat=None、lng=None。
    """
    try:
        lat = float(request.args.get("lat")); lng = float(request.args.get("lng"))
    except (TypeError, ValueError):
        return jsonify({"error": "缺少或错误的 lat/lng"}), 400

    best, dmin = None, float("inf")
    for name, info in BUILDINGS.items():
        d = haversine(lat, lng, info["lat"], info["lng"])
        if d < dmin:
            dmin, best = d, name

    if best is None:
        return jsonify({"name": "未知建筑", "distance": None, "lat": None, "lng": None})

    snap = BUILDINGS[best]  # 标准坐标
    if dmin <= 80:
        return jsonify({
            "name": best,
            "distance": round(dmin, 2),
            "lat": snap["lat"],
            "lng": snap["lng"]
        })
    else:
        return jsonify({"name": "未知建筑", "distance": round(dmin, 2), "lat": None, "lng": None})

@app.route("/picked", methods=["GET"])
def picked_list():
    return jsonify(PICKED)

@app.route("/picked", methods=["POST"])
def picked_add():
    try:
        data = request.get_json(force=True)
        name = str(data["name"]).strip()
        lat  = float(data["lat"]);  lng = float(data["lng"])
        if not name:
            return jsonify({"error": "name 不能为空"}), 400
    except Exception:
        return jsonify({"error": "参数需要 JSON：{name, lat, lng}"}), 400

    new_id, existed = append_picked(name, lat, lng)
    return jsonify({"ok": True, "id": new_id, "existed": existed})

@app.route("/picked/<int:item_id>", methods=["DELETE"])
def picked_delete(item_id: int):
    idx = next((i for i, row in enumerate(PICKED) if row["id"] == item_id), None)
    if idx is None:
        return jsonify({"error": "not found"}), 404
    del PICKED[idx]
    # 重新编号，保持 1,2,3... 连续
    for i, row in enumerate(PICKED, start=1):
        row["id"] = i
    save_picked_all()
    global NEXT_ID
    NEXT_ID = len(PICKED) + 1
    return jsonify({"ok": True})

@app.route("/picked/reset", methods=["POST"])
def picked_reset():
    """每次刷新页面前端会调用此接口，清空本次会话记录"""
    global PICKED, NEXT_ID
    with LOCK:
        PICKED = []; NEXT_ID = 1
        os.makedirs(os.path.dirname(PICKED_TXT), exist_ok=True)
        open(PICKED_TXT, "w", encoding="utf-8").close()
    return jsonify({"ok": True, "reset": True})

@app.post("/mst/prim")
def mst_prim():
    build_map_from_buildings()
    graph_reader_main()
    Nodes, Matrix = read_matrix_to_file(file_path("data/matrix.txt"))

    parent, edges, total = prim(Nodes, Matrix, start=0, verbose=False, save_to_file=True)

    edges_json = [
        {"u_name": Nodes[u], "v_name": Nodes[v], "dist_km": round(d,2)}
        for (u, v, d) in edges
    ]
    return jsonify({"algo":"prim", "total_km": total, "edges": edges_json})

@app.post("/mst/<algo>")
def mst_any(algo: str):
    """
    动态选择算法：algo in {"prim","kruskal"}
    """
    try:
        build_map_from_buildings()
        graph_reader_main()
        Nodes, Matrix = read_matrix_to_file(file_path("data/matrix.txt"))

        if algo == "prim":
            parent, edges, total = prim(Nodes, Matrix, start=0, verbose=False, save_to_file=True)
        elif algo == "kruskal":
            parent, edges, total = kruskal(Nodes, Matrix, verbose=False, save_to_file=True)
        else:
            return jsonify({"error": f"unknown algo: {algo}"}), 400

        edges_json = [
            {"u_name": Nodes[u], "v_name": Nodes[v], "dist_km": round(d, 2)}
            for (u, v, d) in edges
        ]
        partial = (len(edges) != max(0, len(Nodes) - 1)) if algo == "kruskal" else False

        return jsonify({"algo": algo, "total_km": total, "edges": edges_json, "partial": partial}), 200

    except Exception as e:
        app.logger.exception("MST failed")
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    load_master()
    load_picked()
    print("项目根：", os.path.dirname(file_path("test.html")))
    print("MASTER_TXT:", MASTER_TXT)
    print("PICKED_TXT:", PICKED_TXT)
    app.run(host="0.0.0.0", port=8080, debug=True)

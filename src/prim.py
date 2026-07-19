#读取文件中矩阵并使用prim算法，最后将其保存到文件中
from graph_reader import read_matrix_to_file, graph_reader_main
from src.geo_to_map import build_map_from_buildings
from src.graph_reader import file_path, print_matrix


#prim算法   O(E log V)
def prim(nodes, matrix, start=0, *, verbose=True, save_to_file=True, filename="data/result.txt"):
    import heapq

    n = len(nodes)
    selected = [False] * n
    parent = [-1] * n
    edges = []
    total = 0.0

    if verbose and n:
        print(f"起点：{nodes[start]}\n")

    if n == 0:
        if save_to_file:
            save_result_to_file(nodes, parent, matrix, total, filename=filename)
        return parent, edges, round(total, 2)

    # 小根堆：(权重, 来自u, 指向v)
    heap = []
    selected[start] = True
    for v in range(n):
        w = matrix[start][v]
        if v != start and w != 0:
            heapq.heappush(heap, (w, start, v))

    while heap and len(edges) < n - 1:
        w, u, v = heapq.heappop(heap)
        if selected[v]:
            continue
        selected[v] = True
        parent[v] = u
        edges.append((u, v, w))
        total += w
        if verbose:
            print(f"选中边：{nodes[u]}---{nodes[v]}, 距离 = {w:.2f}")

        # 将 v 的可用边推进堆
        for x in range(n):
            ww = matrix[v][x]
            if x != v and not selected[x] and ww != 0:
                heapq.heappush(heap, (ww, v, x))

    if verbose:
        print("\n prim算法")
        for (u, v, d) in edges:
            print(f"{nodes[u]}---->{nodes[v]}, 距离 = {d:.2f}")
        print(f"\n 一共选了{len(edges)}条边")
        print(f"\n 管道总长度：{total:.2f} km")

    if save_to_file:
        save_result_to_file(nodes, parent, matrix, total, filename=filename)

    return parent, edges, round(total, 2)

#保存至文件
def save_result_to_file(nodes,parent,matrix,total,filename="data/result.txt"):

    path = file_path(filename)

    with open(path,"w",encoding="utf-8") as f:
        f.write("========= 最优管线方案（Prim算法） =========\n")
        for i in range(1, len(nodes)):
            line = f"{nodes[parent[i]]} --- {nodes[i]}, 距离 = {matrix[parent[i]][i]:.2f}\n"
            f.write(line)
        f.write("------------------------------------------\n")
        f.write(f"一共选了：{len(nodes)-1} 条边 \n")
        f.write(f"总管线长度：{total:.2f} km\n")

    print(f"结果已保存至 {filename}")



class _DSU:
    def __init__(self, n: int):
        self.p = list(range(n))
        self.r = [0] * n
    def find(self, x: int) -> int:
        if self.p[x] != x:
            self.p[x] = self.find(self.p[x])
        return self.p[x]
    def union(self, a: int, b: int) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.r[ra] < self.r[rb]:
            ra, rb = rb, ra
        self.p[rb] = ra
        if self.r[ra] == self.r[rb]:
            self.r[ra] += 1
        return True

# Kruskal 算法
def kruskal(nodes, matrix, *, verbose=True, save_to_file=True, filename="data/result.txt"):
    n = len(nodes)
    dsu = _DSU(n)

    # 收集上三角非零边
    all_edges = []
    for i in range(n):
        row = matrix[i]
        for j in range(i + 1, n):
            w = row[j]
            if w != 0:
                all_edges.append((w, i, j))

    # 按权重升序（相同权重再按端点保证稳定确定性）
    all_edges.sort(key=lambda x: (x[0], x[1], x[2]))

    chosen = []
    total = 0.0
    for w, u, v in all_edges:
        if dsu.union(u, v):
            chosen.append((u, v, w))
            total += w
            if verbose:
                print(f"选中边：{nodes[u]}---{nodes[v]}, 距离 = {w:.2f}")
            if len(chosen) == n - 1:
                break

    # 构造 parent（以 0 为根，BFS）
    parent = [-1] * n
    if n:
        from collections import deque
        g = [[] for _ in range(n)]
        for u, v, _ in chosen:
            g[u].append(v)
            g[v].append(u)
        root = 0
        q = deque([root])
        seen = [False] * n
        seen[root] = True
        while q:
            x = q.popleft()
            for y in g[x]:
                if not seen[y]:
                    seen[y] = True
                    parent[y] = x
                    q.append(y)

    if verbose:
        print("\n kruskal算法")
        for (u, v, d) in chosen:
            print(f"{nodes[u]}---->{nodes[v]}, 距离 = {d:.2f}")
        print(f"\n 一共选了{len(chosen)}条边")
        print(f"\n 管道总长度：{total:.2f} km")

    if save_to_file:
        save_result_to_file_kruskal(nodes, chosen, total, filename=filename)

    return parent, chosen, round(total, 2)

def save_result_to_file_kruskal(nodes, edges, total, filename="data/result.txt"):
    """保存 Kruskal 结果（不影响你原来的 Prim 保存函数）"""
    path = file_path(filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write("========= 最优管线方案（Kruskal算法） =========\n")
        for (u, v, d) in edges:
            f.write(f"{nodes[u]} --- {nodes[v]}, 距离 = {d:.2f}\n")
        f.write("------------------------------------------\n")
        f.write(f"一共选了：{len(edges)} 条边 \n")
        f.write(f"总管线长度：{total:.2f} km\n")
    print(f"结果已保存至 {filename}")


if __name__ == "__main__":
    build_map_from_buildings()
    graph_reader_main()
    Nodes,Matrix = read_matrix_to_file("data/matrix.txt")
    print_matrix(Nodes,Matrix)
    prim(Nodes,Matrix)
    kruskal(Nodes, Matrix, filename="data/result.txt")



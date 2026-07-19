# 读取map.txt生成无向图，提供打印和矩阵导出
from tabulate import tabulate
import os

#获取根目录
def file_path(filename):

    base_dir = os.path.dirname(os.path.dirname(__file__))
    path = os.path.join(base_dir, filename)

    return path


#转成无向图
def read_graph_from_file(path):
    graph = {}

    with open(path,'r',encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            building1,building2,dis = line.strip().split()
            dis = float(dis)
            graph.setdefault(building1,{})[building2] = dis
            graph.setdefault(building2,{})[building1] = dis

    return graph

#打印无向图
def print_graph(graph):
    for node,edges in graph.items():
        print(node,'-->',edges)

#转换为邻接矩阵
def graph_to_matrix(graph):
    nodes = list(graph.keys())
    n = len(nodes)

    matrix = [[0] * n for _ in range(n)]

    for i,a in enumerate(nodes):
        for j,b in enumerate(nodes):
            if a == b:
                matrix[i][j] = 0
            else:
                matrix[i][j] = graph[a].get(b,0)

    return nodes,matrix

#邻接矩阵打印
def print_matrix(nodes,matrix):
    print(tabulate(matrix,headers=nodes,showindex=nodes,floatfmt=".2f",tablefmt="github"))

#邻接矩阵保存至文件
def save_matrix_to_file(nodes,matrix,filename="data/matrix.txt"):
    path = file_path(filename)
    with open(path,"w",encoding="utf-8") as f:
        f.write(str(len(nodes)) + "\n")
        f.write(" ".join(nodes) + "\n")
        for row in matrix:
            f.write(" ".join(f"{val:.2f}" for val in row) + "\n")

    print("写入路径：", path)

    print(f"邻接矩阵已经保存至{filename}")

#读取文件中的矩阵
def read_matrix_to_file(filename="data/matrix.txt"):
    path = file_path(filename)
    with open(path,"r",encoding="utf-8") as f:
        n = int(f.readline().strip())
        nodes = f.readline().strip().split()
        matrix = []
        for _ in range(n):
            row = list(map(float,f.readline().strip().split()))
            matrix.append(row)

    return nodes,matrix



def graph_reader_main():
    path = file_path("data/map.txt")
    graph = read_graph_from_file(path)
    nodes, matrix = graph_to_matrix(graph)
    print_matrix(nodes, matrix)
    save_matrix_to_file(nodes, matrix)

    nodes1,matrix1 = read_matrix_to_file()
    print(nodes)
    print(matrix)
    print_matrix(nodes1,matrix1)



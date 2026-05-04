"""
Utilitário para carregar modelos 3D no formato Wavefront (.obj).

Lê vértices (v), coordenadas de textura (vt) e faces (f),
triangula faces poligonais via fan triangulation e retorna
um array achatado no formato [x, y, z, u, v, ...] pronto
para envio ao GPU.
"""

import numpy as np


def load_obj(filename):
    """
    Carrega um arquivo .obj e retorna os dados de vértice como array NumPy.

    Retorna:
        np.ndarray de float32 com stride 5 (x, y, z, u, v) por vértice.
    """
    vertices = []
    textures = []
    faces_v = []
    faces_t = []

    with open(filename, "r") as f:
        for line in f:
            if line.startswith("v "):
                vertices.append([float(x) for x in line.split()[1:4]])
            elif line.startswith("vt "):
                textures.append([float(x) for x in line.split()[1:3]])
            elif line.startswith("f "):
                parts = line.split()[1:]
                poly_v = []
                poly_t = []
                for p in parts:
                    vals = p.split("/")
                    poly_v.append(int(vals[0]) - 1)
                    t_idx = int(vals[1]) - 1 if len(vals) > 1 and vals[1] else 0
                    poly_t.append(t_idx)

                # Fan triangulation para faces com mais de 3 vértices
                for i in range(1, len(poly_v) - 1):
                    faces_v.extend([poly_v[0], poly_v[i], poly_v[i + 1]])
                    faces_t.extend([poly_t[0], poly_t[i], poly_t[i + 1]])

    # Coordenada de textura padrão caso o modelo não defina vt
    if not textures:
        textures = [[0.0, 0.0]]
        faces_t = [0] * len(faces_v)

    vertices = np.array(vertices, dtype=np.float32)
    textures = np.array(textures, dtype=np.float32)

    # Montar array final intercalado [x, y, z, u, v] por vértice de face
    vertex_data = np.hstack((vertices[faces_v], textures[faces_t]))
    return vertex_data.flatten()

"""
Projeto 2 — Cena 3D com OpenGL 3.3+
Computação Gráfica (SCC0250) — ICMC/USP

Cenário: sala de aula com professor e alunos no interior,
greve com grevistas, barricada de cadeiras, caixa de som
e guarda na porta do lado externo.

Controles:
  W/A/S/D  — Mover câmera
  Q/E      — Descer / Subir câmera
  Setas    — Rotacionar câmera
  1/2      — Diminuir / Aumentar escala do chapéu
  3/4      — Mover professor para esquerda / direita
  5/6      — Fechar / Abrir a porta
  P        — Alternar wireframe
  ESC      — Sair
"""

import glfw
from OpenGL.GL import *
import numpy as np
import glm
import math
from PIL import Image
from shader_s import Shader
import load_utils


# ====================================================================
# Carregamento de texturas
# ====================================================================

def load_texture(path):
    """Carrega uma imagem como textura OpenGL e retorna o ID da textura."""
    if not path:
        return 0
    try:
        img = Image.open(path)
        img = img.transpose(Image.FLIP_TOP_BOTTOM)
        img = img.convert("RGBA")
        img_data = np.frombuffer(img.tobytes(), np.uint8)

        texture = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, texture)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, img.width, img.height,
                     0, GL_RGBA, GL_UNSIGNED_BYTE, img_data)
        glGenerateMipmap(GL_TEXTURE_2D)
        return texture
    except Exception as e:
        print(f"Erro ao carregar textura {path}: {e}")
        return 0


# ====================================================================
# Classe GameObject — representa um objeto 3D na cena
# ====================================================================

class GameObject:
    """
    Encapsula um modelo .obj com textura ou cor sólida.

    Atributos de transformação:
        pos   — posição no mundo
        rot   — rotação em radianos (x, y, z)
        scale — escala nos três eixos
        pivot — ponto de pivô para rotação
    """

    def __init__(self, obj_file, tex_file=None, color=None):
        verts = load_utils.load_obj(obj_file)
        self.vertex_count = len(verts) // 5 if len(verts) > 0 else 0
        self.texture = load_texture(tex_file) if tex_file else None
        self.color = color if color is not None else glm.vec4(1, 1, 1, 1)

        # Configurar VAO/VBO com layout: [x, y, z, u, v]
        self.vao = glGenVertexArrays(1)
        self.vbo = glGenBuffers(1)
        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        if len(verts) > 0:
            glBufferData(GL_ARRAY_BUFFER, verts.nbytes, verts, GL_STATIC_DRAW)

        # Atributo 0: posição (vec3)
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 5 * 4, ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)
        # Atributo 1: coordenada de textura (vec2)
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 5 * 4, ctypes.c_void_p(12))
        glEnableVertexAttribArray(1)

        self.pos = glm.vec3(0, 0, 0)
        self.rot = glm.vec3(0, 0, 0)
        self.scale = glm.vec3(1, 1, 1)
        self.pivot = glm.vec3(0, 0, 0)

    def draw(self, shader):
        """Desenha o objeto: Model = T * Pivot * Ry * Rx * Rz * Pivot⁻¹ * S."""
        if self.vertex_count == 0:
            return

        model = glm.translate(glm.mat4(1.0), self.pos)
        model = glm.translate(model, self.pivot)
        model = glm.rotate(model, self.rot.y, glm.vec3(0, 1, 0))
        model = glm.rotate(model, self.rot.x, glm.vec3(1, 0, 0))
        model = glm.rotate(model, self.rot.z, glm.vec3(0, 0, 1))
        model = glm.translate(model, -self.pivot)
        model = glm.scale(model, self.scale)

        glUniformMatrix4fv(
            glGetUniformLocation(shader.ID, "model"),
            1, GL_FALSE, glm.value_ptr(model))

        if self.texture:
            glUniform1i(glGetUniformLocation(shader.ID, "use_texture"), 1)
            glActiveTexture(GL_TEXTURE0)
            glBindTexture(GL_TEXTURE_2D, self.texture)
            glUniform1i(glGetUniformLocation(shader.ID, "imagem"), 0)
        else:
            glUniform1i(glGetUniformLocation(shader.ID, "use_texture"), 0)
            glUniform4fv(
                glGetUniformLocation(shader.ID, "solid_color"),
                1, glm.value_ptr(self.color))

        glBindVertexArray(self.vao)
        glDrawArrays(GL_TRIANGLES, 0, self.vertex_count)


# ====================================================================
# Estado global da câmera e variáveis de interação
# ====================================================================

camera_pos   = glm.vec3(0.0, 2.0, 5.0)
camera_front = glm.vec3(0.0, 0.0, -1.0)
camera_up    = glm.vec3(0.0, 1.0, 0.0)
yaw   = -90.0
pitch = 0.0

wireframe = False

# Variáveis de transformação controladas pelo teclado
hat_scale_val = 1.0
prof_x_val = 0.0
door_rot_y = 0.0


def key_callback(window, key, scancode, action, mods):
    """Callbacks de tecla única (toggle wireframe, sair)."""
    global wireframe
    if action != glfw.PRESS:
        return
    if key == glfw.KEY_P:
        wireframe = not wireframe
        glPolygonMode(GL_FRONT_AND_BACK, GL_LINE if wireframe else GL_FILL)
    elif key == glfw.KEY_ESCAPE:
        glfw.set_window_should_close(window, True)


def process_input(window, delta_time):
    """Processa entrada contínua: movimentação da câmera e transformações."""
    global camera_pos, camera_front, camera_up, yaw, pitch
    global hat_scale_val, prof_x_val, door_rot_y

    speed = 5.0 * delta_time
    rot_speed = 100.0 * delta_time

    # --- Movimentação da câmera ---
    if glfw.get_key(window, glfw.KEY_W) == glfw.PRESS:
        camera_pos += speed * camera_front
    if glfw.get_key(window, glfw.KEY_S) == glfw.PRESS:
        camera_pos -= speed * camera_front
    if glfw.get_key(window, glfw.KEY_A) == glfw.PRESS:
        camera_pos -= glm.normalize(glm.cross(camera_front, camera_up)) * speed
    if glfw.get_key(window, glfw.KEY_D) == glfw.PRESS:
        camera_pos += glm.normalize(glm.cross(camera_front, camera_up)) * speed
    if glfw.get_key(window, glfw.KEY_Q) == glfw.PRESS:
        camera_pos.y -= speed
    if glfw.get_key(window, glfw.KEY_E) == glfw.PRESS:
        camera_pos.y += speed

    # --- Rotação da câmera ---
    if glfw.get_key(window, glfw.KEY_LEFT) == glfw.PRESS:
        yaw -= rot_speed
    if glfw.get_key(window, glfw.KEY_RIGHT) == glfw.PRESS:
        yaw += rot_speed
    if glfw.get_key(window, glfw.KEY_UP) == glfw.PRESS:
        pitch += rot_speed
    if glfw.get_key(window, glfw.KEY_DOWN) == glfw.PRESS:
        pitch -= rot_speed

    pitch = max(-89.0, min(89.0, pitch))

    front = glm.vec3()
    front.x = math.cos(glm.radians(yaw)) * math.cos(glm.radians(pitch))
    front.y = math.sin(glm.radians(pitch))
    front.z = math.sin(glm.radians(yaw)) * math.cos(glm.radians(pitch))
    camera_front = glm.normalize(front)

    # --- Transformações interativas ---
    # Teclas 1/2: escala do chapéu (limite 0.1 a 5.0)
    if glfw.get_key(window, glfw.KEY_1) == glfw.PRESS:
        hat_scale_val -= speed * 0.5
    if glfw.get_key(window, glfw.KEY_2) == glfw.PRESS:
        hat_scale_val += speed * 0.5
    hat_scale_val = max(0.1, min(5.0, hat_scale_val))

    # Teclas 3/4: translação do professor no eixo X (limite -7 a 7)
    if glfw.get_key(window, glfw.KEY_3) == glfw.PRESS:
        prof_x_val -= speed * 0.5
    if glfw.get_key(window, glfw.KEY_4) == glfw.PRESS:
        prof_x_val += speed * 0.5
    prof_x_val = max(-7.0, min(7.0, prof_x_val))

    # Teclas 5/6: rotação da porta (0 a π/2 radianos)
    if glfw.get_key(window, glfw.KEY_5) == glfw.PRESS:
        door_rot_y = max(0.0, door_rot_y - rot_speed * 0.02)
    if glfw.get_key(window, glfw.KEY_6) == glfw.PRESS:
        door_rot_y = min(1.5708, door_rot_y + rot_speed * 0.02)

    # Limites de exploração da câmera
    camera_pos.x = max(-18.0, min(18.0, camera_pos.x))
    camera_pos.z = max(-18.0, min(18.0, camera_pos.z))
    camera_pos.y = max(0.2, camera_pos.y)


# ====================================================================
# Função principal
# ====================================================================

def main():
    # --- Inicialização GLFW / OpenGL ---
    if not glfw.init():
        return

    glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
    glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
    glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
    glfw.window_hint(glfw.OPENGL_FORWARD_COMPAT, GL_TRUE)

    window = glfw.create_window(1024, 768, "Projeto 2 - Cena OpenGL", None, None)
    if not window:
        glfw.terminate()
        return

    glfw.make_context_current(window)
    glfw.set_key_callback(window, key_callback)
    glEnable(GL_DEPTH_TEST)

    shader = Shader("vertex_shader.vs", "fragment_shader.fs")
    shader.use()

    # ==================================================================
    # Carregamento dos 10 modelos 3D
    # ==================================================================
    print("Carregando modelos...")

    table = GameObject(
        "obj_files/mesa/uploads_files_2925731_Table.obj",
        "obj_files/mesa/Wood_I_Color.png")

    chair = GameObject(
        "obj_files/cadeira/uploads_files_3104459_office+chair.obj",
        "obj_files/cadeira/Leather026_2K_Color.png")

    prof = GameObject(
        "obj_files/professor/uploads_files_2104560_Humano_01Business_01_100K.obj",
        "obj_files/professor/Humano_01Business_01_Diffuse01.jpg")

    hat = GameObject(
        "obj_files/chapeu/black_hat_01.obj",
        "obj_files/chapeu/hat_Mat_Specular.png")
    hat.pivot = glm.vec3(0, -0.057, 0)  # Pivô na base para escala crescer para cima

    student = GameObject(
        "obj_files/aluno/00079_Nash002_Basics_Free.obj",
        "obj_files/aluno/00079_Nash002_Diffuse.jpg")

    striker1 = GameObject(
        "obj_files/grevista/tipo1/uploads_files_5863141_bradw.obj",
        "obj_files/grevista/tipo1/uploads_files_5863141_bradw.bmp")

    striker2 = GameObject(
        "obj_files/grevista/tipo2/uploads_files_5863366_Adam.obj",
        "obj_files/grevista/tipo2/uploads_files_5863366_Adam.bmp")

    speaker = GameObject(
        "obj_files/caixa_som/Classic Speaker 3D OBJ.obj",
        "obj_files/caixa_som/Classic Speaker Texture.png")

    guard = GameObject(
        "obj_files/guarda/Man_in_black_dress_0227.OBJ",
        "obj_files/guarda/Man_in_black_dress_0227.BMP")

    door = GameObject(
        "obj_files/porta/10057_wooden_door_v3_iterations-2.obj",
        "obj_files/porta/10057_wooden_door_v1_diffuse.jpg")

    # ==================================================================
    # Primitivas e cores do ambiente
    # ==================================================================
    gray_color  = glm.vec4(0.6, 0.6, 0.6, 1.0)   # Piso interno
    white_color = glm.vec4(0.85, 0.85, 0.85, 1.0)    # Paredes
    roof_color  = glm.vec4(0.8, 0.8, 0.8, 1.0)    # Teto
    grass_color = glm.vec4(0.3, 0.6, 0.3, 1.0)    # Grama exterior

    floor_indoor  = GameObject("primitive_plane.obj", None, gray_color)
    floor_outdoor = GameObject("primitive_plane.obj", None, grass_color)
    skybox        = GameObject("primitive_sphere.obj",
                               "obj_files/skybox/Hazy_Afternoon_Backplate_001.png")

    wall_left    = GameObject("primitive_cube.obj", None, white_color)
    wall_right   = GameObject("primitive_cube.obj", None, white_color)
    wall_back    = GameObject("primitive_cube.obj", None, white_color)
    wall_front_l = GameObject("primitive_cube.obj", None, white_color)
    wall_front_r = GameObject("primitive_cube.obj", None, white_color)
    wall_front_t = GameObject("primitive_cube.obj", None, white_color)
    ceiling      = GameObject("primitive_plane.obj", None, roof_color)

    # ==================================================================
    # Layout da cena
    # ==================================================================
    print("Configurando layout da cena...")

    # --- Estrutura da sala: x ∈ [-8, 8], z ∈ [-15, -1], y ∈ [0, 5] ---
    floor_indoor.scale = glm.vec3(8.0, 1.0, 7.0)
    floor_indoor.pos   = glm.vec3(0, 0.0, -8.0)

    ceiling.scale = glm.vec3(8.0, 1.0, 7.0)
    ceiling.pos   = glm.vec3(0, 5.0, -8.0)

    wall_left.scale  = glm.vec3(0.1, 2.5, 7.0)
    wall_left.pos    = glm.vec3(-8.1, 2.5, -8.0)

    wall_right.scale = glm.vec3(0.1, 2.5, 7.0)
    wall_right.pos   = glm.vec3(8.1, 2.5, -8.0)

    wall_back.scale  = glm.vec3(8.0, 2.5, 0.1)
    wall_back.pos    = glm.vec3(0, 2.5, -15.1)

    # Parede frontal com abertura para porta (largura 1.4m, altura 3m)
    wall_front_l.scale = glm.vec3(3.65, 2.5, 0.1)
    wall_front_l.pos   = glm.vec3(-4.35, 2.5, -0.9)

    wall_front_r.scale = glm.vec3(3.65, 2.5, 0.1)
    wall_front_r.pos   = glm.vec3(4.35, 2.5, -0.9)

    wall_front_t.scale = glm.vec3(0.7, 1.0, 0.1)
    wall_front_t.pos   = glm.vec3(0.0, 4.0, -0.9)

    # --- Porta (modelo Z-up, rotação -π/2 em X para ficar em pé) ---
    door.scale = glm.vec3(0.015, 0.015, 0.015)
    door.pos   = glm.vec3(0, -0.1, -0.9)
    door.rot   = glm.vec3(-1.5708, 0.0, 0)
    door.pivot = glm.vec3(-45.47 * 0.015, 0.0, 0.0)  # Pivô na dobradiça esquerda

    # --- Piso externo e skybox ---
    floor_outdoor.scale = glm.vec3(100.0, 1.0, 100.0)
    floor_outdoor.pos   = glm.vec3(0, -0.02, 0.0)

    skybox.scale = glm.vec3(150.0, 150.0, 150.0)

    # ==================== Interior da sala ====================

    # Professor (escala 0.01: altura ≈ 1.85m)
    prof.scale = glm.vec3(0.01)
    prof.pos   = glm.vec3(0, 0, -13.0)
    prof.rot   = glm.vec3(0, 0, 0)  # Olhando para os alunos (+Z)

    teacher_table_pos = glm.vec3(0, 0, -12.0)

    # Alunos: 2 fileiras × 3 colunas (escala 0.025: altura ≈ 1.73m)
    student_layout = [
        (-4.0, -8.0), (0.0, -8.0), (4.0, -8.0),
        (-4.0, -4.0), (0.0, -4.0), (4.0, -4.0),
    ]
    student.scale = glm.vec3(0.025)
    student.rot   = glm.vec3(0, 3.14, 0)  # Olhando para o professor (-Z)

    table.scale = glm.vec3(2.0, 2.0, 2.0)
    table.rot   = glm.vec3(0, 1.57, 0)

    chair.scale = glm.vec3(1.2, 1.2, 1.2)

    # ==================== Porta / Barricada ====================

    # Guarda na porta (escala 0.001: altura ≈ 1.62m)
    guard.scale = glm.vec3(0.001)
    guard.pos   = glm.vec3(0.3, 0.581, -0.5)
    guard.rot   = glm.vec3(-0.4, 2.5, 0.12)

    # Cadeiras empilhadas bloqueando a entrada
    barricade_positions = [
        (-0.5, 0.3), (0.5, 0.3), (0.0, 0.8),
        (-1.0, 0.7), (1.0, 0.7), (-0.3, 1.3),
        (0.7, 1.2), (-0.8, 1.5), (0.3, 1.7),
    ]

    # ==================== Exterior (greve) ====================

    # Grevista tipo 1 (escala 0.3: altura ≈ 1.73m)
    striker1.scale = glm.vec3(0.3)

    # Grevista tipo 2 (escala 0.35: altura ≈ 1.77m)
    striker2.scale = glm.vec3(0.35)

    # Posições dos grevistas olhando para a sala (-Z)
    strikers_layout = [
        (striker1, glm.vec3(-3,  1.38,  3.5)),
        (striker2, glm.vec3(-1,  0.375, 4.0)),
        (striker1, glm.vec3( 1,  1.38,  3.5)),
        (striker2, glm.vec3( 3,  0.375, 4.5)),
        (striker1, glm.vec3(-2,  1.38,  5.5)),
        (striker2, glm.vec3( 0,  0.375, 5.0)),
        (striker1, glm.vec3( 2,  1.38,  6.0)),
        (striker2, glm.vec3(-1,  0.375, 6.5)),
    ]
    for s_obj, _ in strikers_layout:
        s_obj.rot = glm.vec3(0, 3.14, 0)

    # Caixa de som
    speaker.scale = glm.vec3(0.5)
    speaker.rot   = glm.vec3(0, 3.14, 0)

    # ==================================================================
    # Loop de renderização
    # ==================================================================
    print("Iniciando renderização...")
    last_frame = glfw.get_time()

    while not glfw.window_should_close(window):
        current_frame = glfw.get_time()
        delta_time = current_frame - last_frame
        last_frame = current_frame

        glfw.poll_events()
        process_input(window, delta_time)

        glClearColor(0.05, 0.05, 0.05, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        # Matrizes de projeção e visualização
        projection = glm.perspective(glm.radians(45.0), 1024.0 / 768.0, 0.1, 150.0)
        view = glm.lookAt(camera_pos, camera_pos + camera_front, camera_up)
        glUniformMatrix4fv(glGetUniformLocation(shader.ID, "projection"),
                           1, GL_FALSE, glm.value_ptr(projection))
        glUniformMatrix4fv(glGetUniformLocation(shader.ID, "view"),
                           1, GL_FALSE, glm.value_ptr(view))

        # Aplicar transformações interativas
        hat.scale = glm.vec3(hat_scale_val)
        prof.pos.x = prof_x_val
        prof.pos.z = -13.0
        door.rot.y = door_rot_y

        # --- Skybox (desabilita depth test para ficar atrás de tudo) ---
        glDisable(GL_DEPTH_TEST)
        skybox.pos = camera_pos + glm.vec3(0, -50.0, 0)
        skybox.draw(shader)
        glEnable(GL_DEPTH_TEST)

        # --- Estrutura da sala ---
        floor_indoor.draw(shader)
        floor_outdoor.draw(shader)
        wall_left.draw(shader)
        wall_right.draw(shader)
        wall_back.draw(shader)
        wall_front_l.draw(shader)
        wall_front_r.draw(shader)
        wall_front_t.draw(shader)
        ceiling.draw(shader)
        door.draw(shader)

        # --- Professor com chapéu ---
        prof.draw(shader)
        hat.pos = prof.pos + glm.vec3(0.13, 1.83, -0.05)
        hat.draw(shader)

        # --- Mesa do professor ---
        table.pos = teacher_table_pos
        table.draw(shader)

        # --- Alunos com mesas ---
        for sx, sz in student_layout:
            table.pos = glm.vec3(sx, 0, sz - 0.8)
            table.draw(shader)
            student.pos = glm.vec3(sx, 0.08, sz)
            student.draw(shader)

        # --- Barricada de cadeiras ---
        for bx, bz in barricade_positions:
            chair.pos = glm.vec3(bx, -0.2, bz)
            chair.rot = glm.vec3(0, bx * 1.5 + bz * 0.8, 0)
            chair.draw(shader)

        # --- Guarda ---
        guard.draw(shader)

        # --- Grevistas ---
        for obj, base_pos in strikers_layout:
            obj.pos = base_pos
            obj.draw(shader)

        # --- Caixa de som ---
        speaker.pos = glm.vec3(-4, -0.1, 5.0)
        speaker.draw(shader)

        glfw.swap_buffers(window)

    glfw.terminate()


if __name__ == "__main__":
    main()

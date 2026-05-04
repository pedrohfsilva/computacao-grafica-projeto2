"""
Classe utilitária para compilar, linkar e gerenciar shaders GLSL.

Lê os arquivos de vertex e fragment shader, compila-os,
cria um programa de shader e fornece métodos para ativá-lo
e enviar uniforms.
"""

from OpenGL.GL import *


class Shader:
    """Gerencia o ciclo de vida de um programa de shader OpenGL."""

    def __init__(self, vertex_path: str, fragment_path: str):
        try:
            with open(vertex_path) as vf:
                vertex_code = vf.read()
            with open(fragment_path) as ff:
                fragment_code = ff.read()
        except IOError:
            print("ERRO: Não foi possível ler os arquivos de shader.")
            return

        # Compilar vertex shader
        vertex = glCreateShader(GL_VERTEX_SHADER)
        glShaderSource(vertex, vertex_code)
        glCompileShader(vertex)
        self._check_errors(vertex, "VERTEX")

        # Compilar fragment shader
        fragment = glCreateShader(GL_FRAGMENT_SHADER)
        glShaderSource(fragment, fragment_code)
        glCompileShader(fragment)
        self._check_errors(fragment, "FRAGMENT")

        # Linkar programa
        self.ID = glCreateProgram()
        glAttachShader(self.ID, vertex)
        glAttachShader(self.ID, fragment)
        glLinkProgram(self.ID)
        self._check_errors(self.ID, "PROGRAM")

        # Shaders individuais não são mais necessários após linkagem
        glDeleteShader(vertex)
        glDeleteShader(fragment)

    def use(self) -> None:
        """Ativa este programa de shader."""
        glUseProgram(self.ID)

    def set_bool(self, name: str, value: bool) -> None:
        glUniform1i(glGetUniformLocation(self.ID, name), int(value))

    def set_int(self, name: str, value: int) -> None:
        glUniform1i(glGetUniformLocation(self.ID, name), value)

    def set_float(self, name: str, value: float) -> None:
        glUniform1f(glGetUniformLocation(self.ID, name), value)

    def _check_errors(self, shader: int, stage: str) -> None:
        """Verifica erros de compilação ou linkagem e imprime o log."""
        if stage != "PROGRAM":
            success = glGetShaderiv(shader, GL_COMPILE_STATUS)
            if not success:
                log = glGetShaderInfoLog(shader).decode()
                print(f"ERRO DE COMPILAÇÃO ({stage}):\n{log}")
        else:
            success = glGetProgramiv(shader, GL_LINK_STATUS)
            if not success:
                log = glGetProgramInfoLog(shader).decode()
                print(f"ERRO DE LINKAGEM ({stage}):\n{log}")
#version 330 core

in vec2 out_texture;
out vec4 FragColor;

uniform sampler2D imagem;
uniform bool use_texture;
uniform vec4 solid_color;

void main(){
    if(use_texture){
        FragColor = texture(imagem, out_texture);
    } else {
        FragColor = solid_color;
    }
}

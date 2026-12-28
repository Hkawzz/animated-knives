#version 120
attribute vec3 aPos;
attribute vec3 aNormal;
attribute vec2 aUv;
uniform mat4 uProj, uModel;
varying vec3 vPos, vNormal;
varying vec2 vUv;
void main() {
    vec4 p = uModel * vec4(aPos, 1.0);
    vPos = p.xyz;
    vNormal = mat3(uModel[0].xyz, uModel[1].xyz, uModel[2].xyz) * aNormal;
    vUv = aUv;
    gl_Position = uProj * p;
}
#version 120
attribute vec3 aPos;
attribute vec3 aNormal;            // u, v, tipo
attribute vec4 aUv;                // cor (ja com a intensidade) e cobertura
uniform mat4 uProj;
varying vec3 vShape;
varying vec4 vColor;
void main() { vShape = aNormal; vColor = aUv; gl_Position = uProj * vec4(aPos, 1.0); }
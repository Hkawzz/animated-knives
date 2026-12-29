#version 120
attribute vec3 aPos;
attribute vec3 aNormal;
attribute vec2 aUv;
#ifdef SKIN                        // luvas: ate 3 ossos por vertice
attribute vec3 aBones, aWeights;
uniform mat4 uProj, uBones[32];
#else
uniform mat4 uProj, uModel;
#endif
varying vec3 vPos, vNormal;
varying vec2 vUv;
void main() {
#ifdef SKIN
    mat4 uModel = uBones[int(aBones.x + 0.5)] * aWeights.x + uBones[int(aBones.y + 0.5)] * aWeights.y + uBones[int(aBones.z + 0.5)] * aWeights.z;
#endif
    vec4 p = uModel * vec4(aPos, 1.0);
    vPos = p.xyz;
    vNormal = mat3(uModel[0].xyz, uModel[1].xyz, uModel[2].xyz) * aNormal;
    vUv = aUv;
    gl_Position = uProj * p;
}
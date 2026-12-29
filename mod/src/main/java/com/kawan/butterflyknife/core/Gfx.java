package com.kawan.butterflyknife.core;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import java.nio.ByteBuffer;
import java.nio.FloatBuffer;
import java.nio.IntBuffer;
import java.util.HashMap;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.concurrent.Callable;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.ThreadFactory;
import org.lwjgl.BufferUtils;
import org.lwjgl.opengl.ContextCapabilities;
import org.lwjgl.opengl.EXTTextureFilterAnisotropic;
import org.lwjgl.opengl.GL11;
import org.lwjgl.opengl.GL12;
import org.lwjgl.opengl.GL13;
import org.lwjgl.opengl.GL14;
import org.lwjgl.opengl.GL15;
import org.lwjgl.opengl.GL20;
import org.lwjgl.opengl.GL30;
import org.lwjgl.opengl.GL33;
import org.lwjgl.opengl.GLContext;

/**
 * Desenho com OpenGL. Usa GL cru entre um par salvar/restaurar completo, de modo que o cache do
 * GlStateManager continua valendo. A faca e desenhada num quadro proprio com antisserrilhado e
 * depois composta sobre a tela, sem tocar na profundidade do mundo.
 */
public final class Gfx {
    /** Dados de um quadro, preenchidos por quem chama. */
    public static final class Frame {
        public KnifeDef knife; public Pose pose; public float[] root = M.identity();
        public float[] viewToWorld = {1,0,0, 0,1,0, 0,0,1};
        public int lightmapTex, skinTex; public float lightU = .97f, lightV = .97f;
        public boolean slim, showArm = true, showSleeve = true; public float r = 1, g = 1, b = 1;
        public GloveDef glove; public GloveDef.Tint tint;                   // null = mao sem luva
        public int kills = -1; public float pulse;                          // contador de abates; negativo = desligado
        public boolean effects = true; public double time; public Effects.Trail trail;
    }

    private static final class Mesh { int vbo, count; final Map<String, int[]> parts = new HashMap<String, int[]>(); }
    private static final class Tex { int id, refs; }
    /** Conjunto de texturas de uma skin ou luva. Mapas iguais em varios conjuntos ocupam a placa de video uma vez so. */
    private static final class Skin { String[] path; Tex[] tex; Library.Image[] img; Future<Library.Image[]> job; int step; boolean failed; int id(int i) { return tex[i] == null ? 0 : tex[i].id; } boolean done() { return job == null && !failed && step == path.length; } }

    private final ExecutorService io = Executors.newSingleThreadExecutor(new ThreadFactory() {
        public Thread newThread(Runnable r) { Thread t = new Thread(r, "ButterflyKnife-Texturas"); t.setDaemon(true); return t; }
    });
    private final FloatBuffer buf = BufferUtils.createFloatBuffer(16);
    private final IntBuffer ints = BufferUtils.createIntBuffer(16);
    private final Library lib; private final Source src; private final int wantedSamples;
    private final Map<String, Mesh> meshes = new HashMap<String, Mesh>(); private Mesh armClassic, armSlim, counter; private final Map<String, Skin> counterSkin = new LinkedHashMap<String, Skin>();
    private final Map<String, Skin> skins = new LinkedHashMap<String, Skin>(8, .75f, true);
    private final Map<String, Skin> gloveSkins = new LinkedHashMap<String, Skin>(4, .75f, true); private final Map<String, Tex> textures = new HashMap<String, Tex>(); private final Map<String, Mesh> gloveMeshes = new HashMap<String, Mesh>(); private final FloatBuffer bones = BufferUtils.createFloatBuffer(16 * GloveDef.MAX_BONES);
    private int gloveProg, prog, layerProg, glowProg, fxProg, fxVbo, blit, quad, env, fboMs, fboTex, rbColor, rbDepth, tex, fw, fh, white;
    private final Map<Integer, Map<String, Integer>> unis = new HashMap<Integer, Map<String, Integer>>(); private Map<String, Integer> uni; private int using; private boolean ready;
    private final FloatBuffer fxBuf = BufferUtils.createFloatBuffer(Effects.MAX_VERTS * Effects.STRIDE);
    public float fov = 54, exposure = 1;

    public Gfx(Library lib, Source src, int samples) { this.lib = lib; this.src = src; wantedSamples = samples; }

    // ------------------------------------------------------------ recursos

    /** Compila e envia as malhas. Chame na thread do OpenGL, dentro de save()/restore(). */
    private void init() {
        ContextCapabilities caps = GLContext.getCapabilities();
        if (!caps.OpenGL30) throw new IllegalStateException("OpenGL 3.0 indisponivel");
        prog = program(lib.vsh, lib.fsh);
        for (KnifeDef k : lib.knives.values()) if (k.fx != null && glowProg == 0) {        // facas com effects.json usam uma variante propria
            glowProg = program(lib.vsh, lib.fsh.replaceFirst("#version 120", "#version 120\n#define GLOW")); fxProg = program(lib.fxVsh, lib.fxFsh); fxVbo = GL15.glGenBuffers();
        }
        for (KnifeDef k : lib.knives.values()) if (!k.layers.isEmpty() && layerProg == 0) layerProg = program(lib.vsh, lib.fsh.replaceFirst("#version 120", "#version 120\n#define LAYER"));
        blit = program("#version 120\nattribute vec3 aPos; varying vec2 uv; void main(){ uv=aPos.xy*.5+.5; gl_Position=vec4(aPos.xy,0.,1.); }",
                       "#version 120\nuniform sampler2D uTex; varying vec2 uv; void main(){ gl_FragColor=texture2D(uTex,uv); }");
        quad = GL15.glGenBuffers(); GL15.glBindBuffer(GL15.GL_ARRAY_BUFFER, quad);
        FloatBuffer q = BufferUtils.createFloatBuffer(18); q.put(new float[] {-1,-1,0, 1,-1,0, 1,1,0, -1,-1,0, 1,1,0, -1,1,0}); q.flip();
        GL15.glBufferData(GL15.GL_ARRAY_BUFFER, q, GL15.GL_STATIC_DRAW);
        armClassic = upload(lib.armClassic, 8); armSlim = upload(lib.armSlim, 8);
        for (KnifeDef k : lib.knives.values()) meshes.put(k.id, upload(k.mesh, 8));
        if (!lib.gloves.isEmpty()) {
            gloveProg = program(lib.vsh.replaceFirst("#version 120", "#version 120\n#define SKIN"), lib.fsh.replaceFirst("#version 120", "#version 120\n#define GLOVE"));
            for (GloveDef g : lib.gloves.values()) gloveMeshes.put(g.id, upload(g.mesh, GloveDef.STRIDE));
        }
        if (lib.counter != null) counter = upload(lib.counter, 8);
        env = texture(lib.env, false);
        GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_WRAP_T, GL12.GL_CLAMP_TO_EDGE);
        Library.Image w = new Library.Image(); w.w = w.h = 1; w.rgba = BufferUtils.createByteBuffer(4); w.rgba.putInt(-1); w.rgba.flip(); white = texture(w, false);
        JsonObject v = lib.view; if (v.has("fov")) fov = v.get("fov").getAsFloat(); if (v.has("exposure")) exposure = v.get("exposure").getAsFloat();
        ready = true;
    }

    private static Mesh upload(Map<String, float[]> parts, int stride) {
        Mesh m = new Mesh(); int n = 0; for (float[] f : parts.values()) n += f.length;
        FloatBuffer b = BufferUtils.createFloatBuffer(n); int at = 0;
        for (Map.Entry<String, float[]> e : parts.entrySet()) {
            b.put(e.getValue()); m.parts.put(e.getKey(), new int[] {at / stride, e.getValue().length / stride}); at += e.getValue().length;
        }
        m.count = n / stride; b.flip(); m.vbo = GL15.glGenBuffers(); GL15.glBindBuffer(GL15.GL_ARRAY_BUFFER, m.vbo);
        GL15.glBufferData(GL15.GL_ARRAY_BUFFER, b, GL15.GL_STATIC_DRAW); return m;
    }

    private static int texture(Library.Image i, boolean mips) {
        int t = GL11.glGenTextures(); GL11.glBindTexture(GL11.GL_TEXTURE_2D, t);
        GL11.glPixelStorei(GL11.GL_UNPACK_ALIGNMENT, 4); GL11.glPixelStorei(GL11.GL_UNPACK_ROW_LENGTH, 0);
        GL11.glPixelStorei(GL11.GL_UNPACK_SKIP_ROWS, 0); GL11.glPixelStorei(GL11.GL_UNPACK_SKIP_PIXELS, 0);
        GL11.glTexImage2D(GL11.GL_TEXTURE_2D, 0, GL11.GL_RGBA8, i.w, i.h, 0, GL11.GL_RGBA, GL11.GL_UNSIGNED_BYTE, (ByteBuffer) i.rgba);
        GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_MAG_FILTER, GL11.GL_LINEAR);
        GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_MIN_FILTER, mips ? GL11.GL_LINEAR_MIPMAP_LINEAR : GL11.GL_LINEAR);
        if (mips) {
            GL30.glGenerateMipmap(GL11.GL_TEXTURE_2D);
            if (GLContext.getCapabilities().GL_EXT_texture_filter_anisotropic)
                GL11.glTexParameterf(GL11.GL_TEXTURE_2D, EXTTextureFilterAnisotropic.GL_TEXTURE_MAX_ANISOTROPY_EXT,
                    Math.min(8, GL11.glGetFloat(EXTTextureFilterAnisotropic.GL_MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
        }
        return t;
    }

    private static int program(String v, String f) {
        int p = GL20.glCreateProgram(), a = shader(GL20.GL_VERTEX_SHADER, v), b = shader(GL20.GL_FRAGMENT_SHADER, f);
        GL20.glAttachShader(p, a); GL20.glAttachShader(p, b);
        GL20.glBindAttribLocation(p, 0, "aPos"); GL20.glBindAttribLocation(p, 1, "aNormal"); GL20.glBindAttribLocation(p, 2, "aUv"); GL20.glBindAttribLocation(p, 3, "aBones"); GL20.glBindAttribLocation(p, 4, "aWeights");
        GL20.glLinkProgram(p); GL20.glDeleteShader(a); GL20.glDeleteShader(b);
        if (GL20.glGetProgrami(p, GL20.GL_LINK_STATUS) == 0) throw new IllegalStateException("link: " + GL20.glGetProgramInfoLog(p, 4096));
        return p;
    }

    private static int shader(int type, String s) {
        int h = GL20.glCreateShader(type); GL20.glShaderSource(h, s); GL20.glCompileShader(h);
        if (GL20.glGetShaderi(h, GL20.GL_COMPILE_STATUS) == 0) throw new IllegalStateException("shader: " + GL20.glGetShaderInfoLog(h, 4096));
        return h;
    }

    /** Prepara a skin aos poucos: leitura em outra thread, um envio por quadro. true quando puder desenhar. */
    public boolean prepare(KnifeDef k, String skin) {
        String dir = "knives/" + k.id + "/skins/" + skin + "/";
        return prepare(skins, 3, k.id + "/" + skin, dir + "color.png", dir + "material.png" + (k.sharedShade.contains(skin) ? "|" + k.detailMap : ""), k.normalMap, k.layers.containsKey(skin) ? k.detailMap : k.fx == null ? null : dir + "glow.png");
    }

    public boolean prepare(GloveDef g) { String d = "gloves/" + g.id + "/"; return prepare(gloveSkins, 2, g.id, d + "color.png", d + "material.png", d + "normal.png"); }

    /** Textura do contador; pode ser chamado a cada quadro. */
    public boolean prepareCounter() { return lib.counter != null && prepare(counterSkin, 1, "counter", "counter/color.png", "counter/material.png", "counter/normal.png"); }

    public boolean ready(GloveDef g) { Skin s = gloveSkins.get(g.id); return s != null && s.done(); }

    /** "material.png|detail.png": a sombra, igual em todas as skins da faca, vem do canal B do segundo arquivo. */
    private Library.Image load(String path) throws Exception {
        int b = path.indexOf('|'); if (b < 0) return Library.image(src.open(path));
        Library.Image m = Library.image(src.open(path.substring(0, b))), d = Library.image(src.open(path.substring(b + 1)));
        if (m.w != d.w || m.h != d.h) throw new java.io.IOException("tamanhos diferentes: " + path);
        for (int i = 0, n = m.w * m.h * 4; i < n; i += 4) m.rgba.put(i, (byte) Math.round(255 * .08f + .92f * (d.rgba.get(i + 2) & 255)));
        return m;
    }

    private boolean prepare(Map<String, Skin> sets, int keep, String key, String... path) {
        Skin s = sets.get(key);
        if (s == null) {
            s = new Skin(); s.path = path; s.tex = new Tex[path.length]; final String[] need = new String[path.length];
            for (int i = 0; i < path.length; i++) if (path[i] != null) {
                Tex t = textures.get(path[i]); if (t == null) { textures.put(path[i], t = new Tex()); need[i] = path[i]; }
                t.refs++; s.tex[i] = t;
            }
            s.job = io.submit(new Callable<Library.Image[]>() {
                public Library.Image[] call() throws Exception { Library.Image[] r = new Library.Image[need.length]; for (int i = 0; i < r.length; i++) if (need[i] != null) r[i] = load(need[i]); return r; }
            });
            sets.put(key, s);
        }
        if (s.failed) return false;
        if (s.job != null) {
            if (!s.job.isDone()) return false;
            try { s.img = s.job.get(); } catch (Exception e) { s.failed = true; s.job = null; throw new IllegalStateException("textura de " + key + ": " + e.getCause(), e); }
            s.job = null;
        }
        if (s.step < path.length) {
            while (s.step < path.length && s.img[s.step] == null) s.step++;
            if (s.step < path.length) {
                save(); try { s.tex[s.step].id = texture(s.img[s.step], true); s.img[s.step++] = null; } finally { restore(); }
                if (s.step < path.length) return false;
            }
            s.img = null;
            Iterator<Skin> it = sets.values().iterator();              // mantem so as mais recentes na placa de video
            while (sets.size() > keep && it.hasNext()) { Skin o = it.next(); if (o != s && o.done()) { free(o); it.remove(); } }
        }
        for (Tex t : s.tex) if (t != null && t.id == 0) return false;      // mapa comum ainda a caminho por outro conjunto
        return true;
    }

    private void free(Skin s) {
        for (int i = 0; i < s.tex.length; i++) if (s.tex[i] != null && --s.tex[i].refs == 0) { if (s.tex[i].id != 0) GL11.glDeleteTextures(s.tex[i].id); textures.remove(s.path[i]); }
    }

    public void dispose() {
        io.shutdownNow();
        for (Tex t : textures.values()) if (t.id != 0) GL11.glDeleteTextures(t.id); textures.clear(); skins.clear(); gloveSkins.clear(); counterSkin.clear(); if (counter != null) GL15.glDeleteBuffers(counter.vbo); counter = null;
        for (Mesh m : meshes.values()) GL15.glDeleteBuffers(m.vbo); meshes.clear(); for (Mesh m : gloveMeshes.values()) GL15.glDeleteBuffers(m.vbo); gloveMeshes.clear(); if (gloveProg != 0) GL20.glDeleteProgram(gloveProg);
        if (ready) { GL15.glDeleteBuffers(armClassic.vbo); GL15.glDeleteBuffers(armSlim.vbo); GL15.glDeleteBuffers(quad); GL11.glDeleteTextures(env); GL11.glDeleteTextures(white); }
        if (prog != 0) GL20.glDeleteProgram(prog); if (layerProg != 0) GL20.glDeleteProgram(layerProg); if (blit != 0) GL20.glDeleteProgram(blit);
        if (glowProg != 0) { GL20.glDeleteProgram(glowProg); GL20.glDeleteProgram(fxProg); GL15.glDeleteBuffers(fxVbo); }
        freeTarget(); ready = false; layerProg = gloveProg = prog = blit = glowProg = fxProg = fxVbo = 0; unis.clear();
    }

    private void freeTarget() {
        if (fboTex == 0) return;
        GL30.glDeleteFramebuffers(fboMs); GL30.glDeleteFramebuffers(fboTex); GL30.glDeleteRenderbuffers(rbColor); GL30.glDeleteRenderbuffers(rbDepth); GL11.glDeleteTextures(tex);
        fboTex = fboMs = 0;
    }

    private void target(int w, int h) {
        if (fboTex != 0 && w == fw && h == fh) return;
        freeTarget(); fw = w; fh = h;
        int s = Math.max(0, Math.min(wantedSamples, GL11.glGetInteger(GL30.GL_MAX_SAMPLES)));
        fboMs = GL30.glGenFramebuffers(); GL30.glBindFramebuffer(GL30.GL_FRAMEBUFFER, fboMs);
        rbColor = GL30.glGenRenderbuffers(); GL30.glBindRenderbuffer(GL30.GL_RENDERBUFFER, rbColor); GL30.glRenderbufferStorageMultisample(GL30.GL_RENDERBUFFER, s, GL11.GL_RGBA8, w, h);
        rbDepth = GL30.glGenRenderbuffers(); GL30.glBindRenderbuffer(GL30.GL_RENDERBUFFER, rbDepth); GL30.glRenderbufferStorageMultisample(GL30.GL_RENDERBUFFER, s, GL14.GL_DEPTH_COMPONENT24, w, h);
        GL30.glFramebufferRenderbuffer(GL30.GL_FRAMEBUFFER, GL30.GL_COLOR_ATTACHMENT0, GL30.GL_RENDERBUFFER, rbColor);
        GL30.glFramebufferRenderbuffer(GL30.GL_FRAMEBUFFER, GL30.GL_DEPTH_ATTACHMENT, GL30.GL_RENDERBUFFER, rbDepth);
        int a = GL30.glCheckFramebufferStatus(GL30.GL_FRAMEBUFFER);
        tex = GL11.glGenTextures(); GL11.glBindTexture(GL11.GL_TEXTURE_2D, tex);
        GL11.glTexImage2D(GL11.GL_TEXTURE_2D, 0, GL11.GL_RGBA8, w, h, 0, GL11.GL_RGBA, GL11.GL_UNSIGNED_BYTE, (ByteBuffer) null);
        GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_MIN_FILTER, GL11.GL_NEAREST); GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_MAG_FILTER, GL11.GL_NEAREST);
        fboTex = GL30.glGenFramebuffers(); GL30.glBindFramebuffer(GL30.GL_FRAMEBUFFER, fboTex);
        GL30.glFramebufferTexture2D(GL30.GL_FRAMEBUFFER, GL30.GL_COLOR_ATTACHMENT0, GL11.GL_TEXTURE_2D, tex, 0);
        int b = GL30.glCheckFramebufferStatus(GL30.GL_FRAMEBUFFER);
        if (a != GL30.GL_FRAMEBUFFER_COMPLETE || b != GL30.GL_FRAMEBUFFER_COMPLETE) throw new IllegalStateException("framebuffer incompleto " + a + "/" + b);
    }

    // ------------------------------------------------------------ estado

    private int sProg, sDraw, sRead, sVao, sRb, sUnpack; private final int[] sSamp = new int[6]; private boolean hasSamplers;

    private void save() {
        sProg = GL11.glGetInteger(GL20.GL_CURRENT_PROGRAM); sDraw = GL11.glGetInteger(GL30.GL_DRAW_FRAMEBUFFER_BINDING); sRead = GL11.glGetInteger(GL30.GL_READ_FRAMEBUFFER_BINDING);
        sVao = GL11.glGetInteger(GL30.GL_VERTEX_ARRAY_BINDING); sRb = GL11.glGetInteger(GL30.GL_RENDERBUFFER_BINDING);
        sUnpack = GL11.glGetInteger(org.lwjgl.opengl.GL21.GL_PIXEL_UNPACK_BUFFER_BINDING);
        GL11.glPushAttrib(GL11.GL_ALL_ATTRIB_BITS); GL30.glBindVertexArray(0); GL11.glPushClientAttrib(GL11.GL_ALL_CLIENT_ATTRIB_BITS);
        GL15.glBindBuffer(org.lwjgl.opengl.GL21.GL_PIXEL_UNPACK_BUFFER, 0);
        hasSamplers = GLContext.getCapabilities().OpenGL33;
        for (int i = 0; i < 6 && hasSamplers; i++) { GL13.glActiveTexture(GL13.GL_TEXTURE0 + i); sSamp[i] = GL11.glGetInteger(GL33.GL_SAMPLER_BINDING); if (sSamp[i] != 0) GL33.glBindSampler(i, 0); }
        GL13.glActiveTexture(GL13.GL_TEXTURE0);
    }

    private void restore() {
        for (int i = 0; i < 6 && hasSamplers; i++) if (sSamp[i] != 0) GL33.glBindSampler(i, sSamp[i]);
        GL30.glBindFramebuffer(GL30.GL_DRAW_FRAMEBUFFER, sDraw); GL30.glBindFramebuffer(GL30.GL_READ_FRAMEBUFFER, sRead); GL30.glBindRenderbuffer(GL30.GL_RENDERBUFFER, sRb);
        GL11.glPopClientAttrib(); GL15.glBindBuffer(org.lwjgl.opengl.GL21.GL_PIXEL_UNPACK_BUFFER, sUnpack); GL30.glBindVertexArray(sVao); GL11.glPopAttrib(); GL20.glUseProgram(sProg);
    }

    // ------------------------------------------------------------ desenho

    public void render(Frame f, String skin) {
        Skin s = skins.get(f.knife.id + "/" + skin);
        if (s == null || !s.done()) return;
        ints.clear(); GL11.glGetInteger(GL11.GL_VIEWPORT, ints); int vx = ints.get(0), vy = ints.get(1), w = ints.get(2), h = ints.get(3);
        if (w <= 0 || h <= 0) return;
        save();
        try {
            if (!ready) init();
            target(w, h);
            GL30.glBindFramebuffer(GL30.GL_FRAMEBUFFER, fboMs); GL11.glDrawBuffer(GL30.GL_COLOR_ATTACHMENT0);
            GL11.glViewport(0, 0, w, h); GL11.glDisable(GL11.GL_SCISSOR_TEST); GL11.glDisable(GL11.GL_STENCIL_TEST); GL11.glDisable(GL11.GL_BLEND); GL11.glDisable(GL11.GL_ALPHA_TEST);
            GL11.glDisable(GL11.GL_COLOR_LOGIC_OP); GL11.glDisable(GL11.GL_POLYGON_OFFSET_FILL); GL11.glDisable(GL30.GL_FRAMEBUFFER_SRGB); GL11.glPolygonMode(GL11.GL_FRONT_AND_BACK, GL11.GL_FILL);
            GL11.glEnable(GL13.GL_MULTISAMPLE); GL11.glEnable(GL11.GL_DEPTH_TEST); GL11.glDepthFunc(GL11.GL_LEQUAL); GL11.glDepthMask(true); GL11.glDepthRange(0, 1);
            GL11.glEnable(GL11.GL_CULL_FACE); GL11.glCullFace(GL11.GL_BACK); GL11.glFrontFace(GL11.GL_CCW); GL11.glColorMask(true, true, true, true);
            GL11.glClearColor(0, 0, 0, 0); GL11.glClearDepth(1); GL11.glClear(GL11.GL_COLOR_BUFFER_BIT | GL11.GL_DEPTH_BUFFER_BIT);

            Skin glove = f.showArm && f.glove != null && f.tint != null ? gloveSkins.get(f.glove.id) : null; if (glove != null && !glove.done()) glove = null;
            float[] proj = M.perspective(fov, (float) w / h, 1.2f, 400); uniforms(f, proj, s, f.knife.layers.get(skin));

            float[][] world = f.knife.rig.solve(f.pose, f.root);
            contact(f, world);
            GL20.glUniform1i(loc("uMode"), 0); bind(0, s.id(0)); bind(1, s.id(1)); bind(2, s.id(2));
            draw(f, world, meshes.get(f.knife.id), false, null); counter(f, world, proj);
            if (f.showArm && f.skinTex != 0) { bind(0, f.skinTex); draw(f, glove == null ? world : shifted(f, world), f.slim ? armSlim : armClassic, true, "sleeve"); }
            if (glove != null) glove(f, world, proj, glove);
            if (f.effects && f.knife.fx != null) effects(f, world, proj);

            GL30.glBindFramebuffer(GL30.GL_READ_FRAMEBUFFER, fboMs); GL30.glBindFramebuffer(GL30.GL_DRAW_FRAMEBUFFER, fboTex);
            GL30.glBlitFramebuffer(0, 0, w, h, 0, 0, w, h, GL11.GL_COLOR_BUFFER_BIT, GL11.GL_NEAREST);
            GL30.glBindFramebuffer(GL30.GL_DRAW_FRAMEBUFFER, sDraw);
            GL11.glViewport(vx, vy, w, h); GL20.glUseProgram(blit); GL20.glUniform1i(GL20.glGetUniformLocation(blit, "uTex"), 0); bind(0, tex);
            GL11.glDisable(GL11.GL_DEPTH_TEST); GL11.glDepthMask(false); GL11.glDisable(GL11.GL_CULL_FACE); GL11.glColorMask(true, true, true, false);
            GL11.glEnable(GL11.GL_BLEND); GL14.glBlendFuncSeparate(GL11.GL_ONE, GL11.GL_ONE_MINUS_SRC_ALPHA, GL11.GL_ONE, GL11.GL_ONE_MINUS_SRC_ALPHA); GL14.glBlendEquation(GL14.GL_FUNC_ADD);
            GL15.glBindBuffer(GL15.GL_ARRAY_BUFFER, quad); GL20.glEnableVertexAttribArray(0); GL20.glVertexAttribPointer(0, 3, GL11.GL_FLOAT, false, 12, 0);
            GL11.glDrawArrays(GL11.GL_TRIANGLES, 0, 6); GL20.glDisableVertexAttribArray(0);
        } finally { restore(); }
    }

    private void uniforms(Frame f, float[] proj, Skin s, float[] layer) {
        Effects e = f.effects && layer == null ? f.knife.fx : null; use(layer != null ? layerProg : e == null ? prog : glowProg); common(f, proj);
        if (layer != null) {
            GL20.glUniform1i(loc("uDetail"), 5); bind(5, s.id(3)); GL20.glUniform4f(loc("uLayer"), layer[0], layer[1], layer[2], layer[3]);
            GL20.glUniform4f(loc("uWear"), layer[4], layer[5], layer[6], layer[7]); GL20.glUniform1f(loc("uWorn"), layer[8]);
        }
        if (e != null) {
            GL20.glUniform1i(loc("uGlow"), 5); bind(5, s.id(3)); GL20.glUniform1f(loc("uPhase"), (float) (2 * Math.PI * (f.time % e.period / e.period)));
            GL20.glUniform4f(loc("uFx"), e.level(f.pose, Effects.GLOW), e.level(f.pose, Effects.SWEEP), M.clamp(e.level(f.pose, Effects.POWER), 0, 1), e.pulse);
            GL20.glUniform3f(loc("uFrom"), e.from[0], e.from[1], e.from[2]); GL20.glUniform3f(loc("uTo"), e.to[0], e.to[1], e.to[2]);
        }
    }

    private void common(Frame f, float[] proj) {
        mat4("uProj", proj);
        buf.clear(); buf.put(f.viewToWorld); buf.flip(); GL20.glUniformMatrix3(loc("uViewToWorld"), false, buf);
        GL20.glUniform2f(loc("uLight"), f.lightU, f.lightV); GL20.glUniform1f(loc("uExposure"), exposure); GL20.glUniform3f(loc("uTint"), f.r, f.g, f.b);
        String[] names = {"uColor", "uMaterial", "uNormal", "uEnv", "uLightmap"};
        for (int i = 0; i < names.length; i++) GL20.glUniform1i(loc(names[i]), i);
        bind(3, env); bind(4, f.lightmapTex == 0 ? white : f.lightmapTex);
    }

    /** Efeitos por cima da faca e do braco, no mesmo quadro proprio: respeitam a profundidade deles e somem com eles. */
    private void effects(Frame f, float[][] world, float[] proj) {
        fxBuf.clear(); int n = f.knife.fx.build(f, world, fxBuf); if (n == 0) return; fxBuf.flip();
        use(fxProg); mat4("uProj", proj); GL20.glUniform1f(loc("uTime"), (float) (f.time % 3600)); Effects e = f.knife.fx;
        GL20.glUniform3f(loc("uFrom"), e.from[0], e.from[1], e.from[2]); GL20.glUniform3f(loc("uTo"), e.to[0], e.to[1], e.to[2]);
        GL11.glDepthMask(false); GL11.glDisable(GL11.GL_CULL_FACE); GL11.glEnable(GL11.GL_BLEND); GL14.glBlendEquation(GL14.GL_FUNC_ADD); GL11.glBlendFunc(GL11.GL_ONE, GL11.GL_ONE_MINUS_SRC_ALPHA);
        GL15.glBindBuffer(GL15.GL_ARRAY_BUFFER, fxVbo); GL15.glBufferData(GL15.GL_ARRAY_BUFFER, fxBuf, GL15.GL_STREAM_DRAW);
        for (int i = 0; i < 3; i++) GL20.glEnableVertexAttribArray(i);
        GL20.glVertexAttribPointer(0, 3, GL11.GL_FLOAT, false, 40, 0); GL20.glVertexAttribPointer(1, 3, GL11.GL_FLOAT, false, 40, 12); GL20.glVertexAttribPointer(2, 4, GL11.GL_FLOAT, false, 40, 24);
        GL11.glDrawArrays(GL11.GL_TRIANGLES, 0, n); for (int i = 0; i < 3; i++) GL20.glDisableVertexAttribArray(i);
    }

    /** So a faca, direto no quadro atual e respeitando a profundidade do mundo (terceira pessoa e telas). */
    public void renderInPlace(Frame f, String skin, float[] proj) {
        Skin s = skins.get(f.knife.id + "/" + skin);
        if (s == null || !s.done()) return;
        save();
        try {
            if (!ready) init();
            GL11.glDisable(GL11.GL_BLEND); GL11.glDisable(GL11.GL_ALPHA_TEST); GL11.glDisable(GL11.GL_COLOR_LOGIC_OP); GL11.glPolygonMode(GL11.GL_FRONT_AND_BACK, GL11.GL_FILL);
            GL11.glEnable(GL11.GL_DEPTH_TEST); GL11.glDepthFunc(GL11.GL_LEQUAL); GL11.glDepthMask(true); GL11.glEnable(GL11.GL_CULL_FACE); GL11.glCullFace(GL11.GL_BACK); GL11.glFrontFace(GL11.GL_CCW);
            uniforms(f, proj, s, f.knife.layers.get(skin)); float[][] world = f.knife.rig.solve(f.pose, f.root); contact(f, world);
            GL20.glUniform1i(loc("uMode"), 0); bind(0, s.id(0)); bind(1, s.id(1)); bind(2, s.id(2));
            draw(f, world, meshes.get(f.knife.id), false, null); counter(f, world, proj);
        } finally { restore(); }
    }

    /** Sombra de contato: capsula do cabo escurece a mao, volume do punho escurece a faca. */
    private void contact(Frame f, float[][] w) {
        JsonObject v = lib.view; float[] cap = {0, 0, 0, 0, 0, 0}; float grip = 0;
        if (f.showArm && f.knife.rig.byName.containsKey("hand") && v.has("contact")) {
            JsonArray c = v.getAsJsonArray("contact"); float[] hand = w[f.knife.rig.byName.get("hand")];
            float[] a = M.point(hand, c.get(0).getAsFloat(), c.get(1).getAsFloat(), c.get(2).getAsFloat()), b = M.point(hand, c.get(3).getAsFloat(), c.get(4).getAsFloat(), c.get(5).getAsFloat());
            cap = new float[] {a[0], a[1], a[2], b[0], b[1], b[2]};
            Integer m = f.knife.rig.channels.get("middle"); grip = m == null ? 1 : M.clamp(f.pose.chan[m], 0, 1);
        }
        GL20.glUniform3f(loc("uCapA"), cap[0], cap[1], cap[2]); GL20.glUniform3f(loc("uCapB"), cap[3], cap[4], cap[5]); GL20.glUniform1f(loc("uGrip"), grip);
    }

    private void draw(Frame f, float[][] world, Mesh m, boolean arm, String shell) {
        GL15.glBindBuffer(GL15.GL_ARRAY_BUFFER, m.vbo);
        for (int i = 0; i < 3; i++) GL20.glEnableVertexAttribArray(i);
        GL20.glVertexAttribPointer(0, 3, GL11.GL_FLOAT, false, 32, 0); GL20.glVertexAttribPointer(1, 3, GL11.GL_FLOAT, false, 32, 12); GL20.glVertexAttribPointer(2, 2, GL11.GL_FLOAT, false, 32, 24);
        for (Rig.Joint j : f.knife.rig.joints) {
            if (j.arm != arm || world[j.index] == null) continue;
            int[] r = m.parts.get(j.mesh); if (r == null) continue;
            boolean sleeve = j.mesh.equals(shell); if (sleeve && !f.showSleeve) continue;
            if (arm) GL20.glUniform1i(loc("uMode"), sleeve ? 3 : j.mesh.equals("forearm") || !f.showSleeve ? 1 : 2);
            mat4("uModel", world[j.index]); GL11.glDrawArrays(GL11.GL_TRIANGLES, r[0], r[1]);
        }
        for (int i = 0; i < 3; i++) GL20.glDisableVertexAttribArray(i);
    }

    private static final int[] SEGMENTS = {63, 6, 91, 79, 102, 109, 125, 7, 127, 111};

    /** Modulo do contador: corpo com texturas proprias e visor de seis digitos calculado no shader. */
    private void counter(Frame f, float[][] world, float[] proj) {
        Skin s = counterSkin.get("counter"); int j = f.knife.counterJoint;
        if (f.kills < 0 || j < 0 || counter == null || s == null || !s.done() || world[j] == null) return;
        int back = using; use(prog); common(f, proj); contact(f, world); mat4("uModel", M.mul(world[j], f.knife.counterAt)); GL20.glUniform1f(loc("uPulse"), f.pulse);
        buf.clear(); int n = Math.min(f.kills, KillCounter.MAX), p = 100000; for (int i = 0; i < 6; i++, p /= 10) buf.put(SEGMENTS[n / p % 10] + (n < p && i < 5 ? 128 : 0)); buf.flip(); GL20.glUniform1(loc("uDigits"), buf);
        GL15.glBindBuffer(GL15.GL_ARRAY_BUFFER, counter.vbo); for (int i = 0; i < 3; i++) { GL20.glEnableVertexAttribArray(i); GL20.glVertexAttribPointer(i, i == 2 ? 2 : 3, GL11.GL_FLOAT, false, 32, i * 12); }
        for (int i = 0; i < 3; i++) bind(i, s.id(i));
        int[] a = counter.parts.get("body"), b = counter.parts.get("screen"); GL20.glUniform1i(loc("uMode"), 0); if (a != null) GL11.glDrawArrays(GL11.GL_TRIANGLES, a[0], a[1]);
        GL20.glUniform1i(loc("uMode"), 4); if (b != null) GL11.glDrawArrays(GL11.GL_TRIANGLES, b[0], b[1]);
        for (int i = 0; i < 3; i++) GL20.glDisableVertexAttribArray(i); GL20.glUniform1f(loc("uPulse"), 0); use(back);
    }

    /** Com luva, a mao da skin some e o antebraco comeca dentro do cano. */
    private static float[][] shifted(Frame f, float[][] world) {
        float[][] w = new float[world.length][];
        for (String n : new String[] {"forearm", "sleeve"}) { int i = f.knife.rig.byName.get(n); w[i] = M.mul(world[i], M.translate(0, 0, f.glove.armShift)); }
        return w;
    }

    /** Malha unica, dobrada na placa de video pelos ossos da mao. */
    private void glove(Frame f, float[][] world, float[] proj, Skin s) {
        Mesh m = gloveMeshes.get(f.glove.id); if (m == null) return;
        use(gloveProg); common(f, proj); contact(f, world); GL20.glUniform1i(loc("uMode"), 0); bind(0, s.id(0)); bind(1, s.id(1)); bind(2, s.id(2));
        bones.clear(); for (float[] b : f.glove.skeleton.pose(world)) bones.put(b); bones.flip(); GL20.glUniformMatrix4(loc("uBones"), false, bones);
        buf.clear(); buf.put(f.tint.rgb); buf.flip(); GL20.glUniform3(loc("uPalette"), buf);
        GL15.glBindBuffer(GL15.GL_ARRAY_BUFFER, m.vbo); int st = GloveDef.STRIDE * 4; int[] size = {3, 3, 2, 3, 3}; for (int i = 0, at = 0; i < 5; at += size[i++] * 4) { GL20.glEnableVertexAttribArray(i); GL20.glVertexAttribPointer(i, size[i], GL11.GL_FLOAT, false, st, at); }
        GL11.glDrawArrays(GL11.GL_TRIANGLES, 0, m.count); for (int i = 0; i < 5; i++) GL20.glDisableVertexAttribArray(i);
    }

    private static void bind(int unit, int t) { GL13.glActiveTexture(GL13.GL_TEXTURE0 + unit); GL11.glBindTexture(GL11.GL_TEXTURE_2D, t); }
    private void mat4(String n, float[] m) { buf.clear(); buf.put(m); buf.flip(); GL20.glUniformMatrix4(loc(n), false, buf); }
    private void use(int p) { GL20.glUseProgram(p); using = p; uni = unis.get(p); if (uni == null) unis.put(p, uni = new HashMap<String, Integer>()); }
    private int loc(String n) { Integer i = uni.get(n); if (i == null) uni.put(n, i = GL20.glGetUniformLocation(using, n)); return i; }
}
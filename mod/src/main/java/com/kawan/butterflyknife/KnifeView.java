package com.kawan.butterflyknife;

import com.kawan.butterflyknife.core.Animator;
import com.kawan.butterflyknife.core.Effects;
import com.kawan.butterflyknife.core.Gfx;
import com.kawan.butterflyknife.core.GloveDef;
import com.kawan.butterflyknife.core.KillCounter;
import com.kawan.butterflyknife.core.KnifeDef;
import com.kawan.butterflyknife.core.Library;
import com.kawan.butterflyknife.core.M;
import com.kawan.butterflyknife.core.Source;
import java.io.IOException;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.Map;
import net.minecraft.client.Minecraft;
import net.minecraft.client.entity.EntityPlayerSP;
import net.minecraft.client.renderer.GlStateManager;
import net.minecraft.client.renderer.OpenGlHelper;
import net.minecraft.client.renderer.texture.ITextureObject;
import net.minecraft.client.resources.IResource;
import net.minecraft.entity.player.EnumPlayerModelParts;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.item.ItemSword;
import net.minecraft.util.MathHelper;
import net.minecraft.util.ResourceLocation;
import org.lwjgl.opengl.GL11;

/** Liga o jogo ao motor: o que esta na mao, golpes, bloqueio, luz, balanco da camera e trocas. */
public final class KnifeView {
    private final Minecraft mc = Minecraft.getMinecraft(); private final Settings cfg;
    private final Animator anim = new Animator(); private final Gfx.Frame frame = new Gfx.Frame(); private final Effects.Trail trail = new Effects.Trail();
    private int heard; private net.minecraft.client.audio.ISound playing;
    private volatile Loaded incoming; private Loaded cur; private volatile int loadId; private boolean broken;
    private String knifeId, shownKnife, shownSkin;
    private final KillCounter kills; private double killAt = -9;
    private Item lastItem; private int lastSlot = -1, lastSwing; private boolean lastSwinging; private Object lastWorld;
    private double lastTime; private float lagYaw, lagPitch, prevYaw, prevPitch, fall, lu = 1, lv = 1; private boolean freshLight = true;

    private static final class Loaded { Library lib; Gfx gfx; }

    KnifeView(Settings cfg, KillCounter kills) { this.cfg = cfg; this.kills = kills; knifeId = cfg.get("knife", "butterfly"); }

    // ------------------------------------------------------------ dados

    private static final Source SOURCE = new Source() {
        private ResourceLocation loc(String p) { return new ResourceLocation(ButterflyKnifeMod.MODID, p); }
        public InputStream open(String p) throws IOException { return Minecraft.getMinecraft().getResourceManager().getResource(loc(p)).getInputStream(); }
        public List<InputStream> openAll(String p) throws IOException {
            List<InputStream> r = new ArrayList<InputStream>();
            for (IResource x : Minecraft.getMinecraft().getResourceManager().getAllResources(loc(p))) r.add(x.getInputStream());
            return r;
        }
    };

    /** Le tudo de novo em segundo plano; a versao atual continua na tela ate a nova ficar pronta. */
    public void reload() {
        final int id = ++loadId;
        Thread t = new Thread("ButterflyKnife-Carregar") {
            public void run() {
                try {
                    long t0 = System.nanoTime(); Loaded l = new Loaded(); l.lib = Library.load(SOURCE); l.gfx = new Gfx(l.lib, SOURCE, cfg.number("msaa", 4));
                    for (Map.Entry<String, String> e : l.lib.errors.entrySet()) ButterflyKnifeMod.LOG.error("Faca {} ignorada: {}", e.getKey(), e.getValue());
                    for (KnifeDef k : l.lib.knives.values()) if (k.warning != null) ButterflyKnifeMod.LOG.error("Faca {}: {}", k.id, k.warning);
                    if (id == loadId) incoming = l;
                    ButterflyKnifeMod.LOG.info("Facas carregadas: {} em {} ms", l.lib.knives.keySet(), (System.nanoTime() - t0) / 1000000);
                } catch (Throwable e) { ButterflyKnifeMod.LOG.error("Falha ao carregar as facas; " + (cur == null ? "a espada normal sera usada" : "mantendo a versao anterior"), e); }
            }
        };
        t.setDaemon(true); t.start();
    }

    private KnifeDef knife() {
        if (cur == null) return null;
        KnifeDef k = cur.lib.knives.get(knifeId); return k != null ? k : cur.lib.knives.values().iterator().next();
    }

    private String skin(KnifeDef k) {
        String s = cfg.get("skin." + k.id, ""); return k.skins.containsKey(s) ? s : k.skins.keySet().iterator().next();
    }

    /** Aplica recargas e trocas. As texturas chegam aos poucos; a faca anterior fica ate a nova estar pronta. */
    private boolean refresh(double now) {
        Loaded in = incoming;
        if (in != null) {
            KnifeDef k = in.lib.knives.get(knifeId); if (k == null) k = in.lib.knives.values().iterator().next();
            if (cur == null || in.gfx.prepare(k, skin(k))) {
                if (cur != null) cur.gfx.dispose();
                cur = in; incoming = null; shownKnife = shownSkin = null; broken = false;
            }
        }
        KnifeDef k = knife(); if (k == null || broken) return false;
        String s = skin(k);
        if (cur.gfx.prepare(k, s)) {
            boolean change = !k.id.equals(shownKnife); shownKnife = k.id; shownSkin = s;
            if (change) anim.draw(k, now);
        }
        return shownKnife != null;
    }

    // ------------------------------------------------------------ teclas

    public void nextKnife() {
        KnifeDef k = knife(); if (k == null || mc.currentScreen != null) return;
        knifeId = next(new ArrayList<String>(cur.lib.knives.keySet()), k.id); cfg.set("knife", knifeId); announce(true);
    }

    public void nextSkin(boolean back) {
        KnifeDef k = knife(); if (k == null || mc.currentScreen != null) return;
        if (k.skins.size() > 1) cfg.set("skin." + k.id, step(new ArrayList<String>(k.skins.keySet()), skin(k), back ? -1 : 1)); announce(false);
    }

    private static String next(List<String> l, String c) { return step(l, c, 1); }
    private static String step(List<String> l, String c, int d) { return l.get((l.indexOf(c) + d + l.size()) % l.size()); }

    /** Nome e posicao da skin ("Lava 12/13"); ao trocar de faca, tambem o nome dela. Faca de skin unica mostra so o nome. */
    private void announce(boolean both) {
        KnifeDef k = knife(); String s = skin(k), lang = mc.gameSettings.language;
        String name = KnifeDef.text(k.names, lang, k.id); int n = k.skins.size();
        if (n > 1) { String t = KnifeDef.text(k.skins.get(s).getAsJsonObject("name"), lang, s) + " \u00a77" + (new ArrayList<String>(k.skins.keySet()).indexOf(s) + 1) + "/" + n; name = both ? name + " \u00a77|\u00a7r " + t : t; }
        mc.ingameGUI.setRecordPlaying(name, false);
    }

    // ------------------------------------------------------------ luvas

    private String shownGlove;

    /** Modelo escolhido, ou null para a mao sem luva. */
    private GloveDef glove() { return cur.lib.gloves.get(cfg.get("glove", "none").trim()); }

    private GloveDef.Tint tint() { GloveDef.Tint t = cur.lib.tints.get(cfg.get("gloveColor", "red").trim()); return t != null ? t : cur.lib.tints.values().iterator().next(); }

    public void nextGlove() {
        if (cur == null || mc.currentScreen != null || cur.lib.gloves.isEmpty()) return;
        List<String> l = new ArrayList<String>(cur.lib.gloves.keySet()); l.add("none"); GloveDef g = glove(); cfg.set("glove", next(l, g == null ? "none" : g.id)); announceGlove();
    }

    public void nextGloveColor() {
        if (cur == null || mc.currentScreen != null || cur.lib.gloves.isEmpty()) return;
        if (glove() != null) cfg.set("gloveColor", next(new ArrayList<String>(cur.lib.tints.keySet()), tint().id)); announceGlove();
    }

    private void announceGlove() {
        GloveDef g = glove(); String lang = mc.gameSettings.language;
        mc.ingameGUI.setRecordPlaying(g == null ? net.minecraft.client.resources.I18n.format("butterflyknife.noglove") : KnifeDef.text(g.names, lang, g.id) + " \u00a77|\u00a7r " + KnifeDef.text(tint().names, lang, tint().id), false);
    }

    /** Luva pronta para desenhar. Enquanto a nova carrega, a anterior continua na mao. */
    private GloveDef readyGlove() {
        GloveDef g = glove(); if (g == null) { shownGlove = null; return null; }
        try { if (cur.gfx.prepare(g)) shownGlove = g.id; }
        catch (RuntimeException e) { ButterflyKnifeMod.LOG.error("Luva {} ignorada", g.id, e); cur.lib.gloves.remove(g.id); return null; }
        g = shownGlove == null ? null : cur.lib.gloves.get(shownGlove); return g != null && cur.gfx.ready(g) ? g : null;
    }

    // ------------------------------------------------------------ contador de abates

    boolean counterOn() { return cfg.on("counter"); }
    void counterOn(boolean b) { cfg.set("counter", "" + b); }
    boolean counterDebug() { return "true".equalsIgnoreCase(cfg.get("counterDebug", "false").trim()); }
    void counterDebug(boolean b) { cfg.set("counterDebug", "" + b); }
    void openCounter() { if (cur != null && mc.currentScreen == null) mc.displayGuiScreen(new CounterScreen(this)); }
    Collection<KnifeDef> knives() { return cur == null ? new ArrayList<KnifeDef>() : cur.lib.knives.values(); }
    KnifeDef current() { return knife(); }
    public KillCounter kills() { return kills; }

    /** Golpe do jogador: so interessa espada na mao e outro jogador como alvo. */
    void hit(net.minecraft.entity.Entity target) {
        if (!counterOn() || mc.thePlayer == null || !(target instanceof net.minecraft.entity.player.EntityPlayer) || target == mc.thePlayer || !isSword(mc.thePlayer.getHeldItem())) return;
        kills.hit(target.getName(), shownKnife != null ? shownKnife : knifeId, time());
    }

    /** Linha do chat. Barra de acao e mensagens que o proprio jogo marca como fala de jogador nao contam. */
    void chat(net.minecraft.util.IChatComponent c, int type) {
        if (type == 2 || !counterOn() || mc.thePlayer == null || c instanceof net.minecraft.util.ChatComponentTranslation && ((net.minecraft.util.ChatComponentTranslation) c).getKey().startsWith("chat.type.")) return;
        net.minecraft.client.multiplayer.ServerData s = mc.getCurrentServerData(); String host = s == null || s.serverIP == null ? "" : s.serverIP.replaceFirst(":\\d+$", ""), text = c.getUnformattedText(); boolean[] known = new boolean[1];
        String k = kills.message(text, host, mc.thePlayer.getName(), time(), known);
        if (k != null && k.equals(shownKnife)) killAt = time();
        if (kills.missed != null) { ButterflyKnifeMod.LOG.info("Kill Counter, abate nao contado: " + kills.missed); kills.missed = null; }
        if (!known[0] && counterDebug() && text.toLowerCase(java.util.Locale.ROOT).contains("morreu")) ButterflyKnifeMod.LOG.info("Kill Counter, linha nao reconhecida: \"" + KillCounter.plain(text).replace("${", "$ {") + "\"");
    }

    private void counter(Gfx.Frame f) {
        f.kills = -1; if (!counterOn() || f.knife.counterJoint < 0) return;
        try { if (!cur.gfx.prepareCounter()) return; } catch (RuntimeException e) { ButterflyKnifeMod.LOG.error("Contador desligado ate a proxima recarga", e); f.knife.counterJoint = -1; return; }
        f.kills = kills.total(f.knife.id); double d = time() - killAt; f.pulse = d < 0 || d > 1.2 || !f.knife.id.equals(shownKnife) ? 0 : (float) Math.exp(-d * 5);
    }

    public void inspect() { if (canShow() && mc.currentScreen == null && isSword(mc.thePlayer.getHeldItem())) anim.inspect(time()); }

    // ------------------------------------------------------------ estado do jogador

    private static double time() { return System.nanoTime() / 1e9; }
    private static boolean isSword(ItemStack s) { return s != null && s.getItem() instanceof ItemSword; }

    private boolean firstPerson() {
        EntityPlayerSP p = mc.thePlayer;
        return p != null && mc.theWorld != null && mc.gameSettings.thirdPersonView == 0 && mc.getRenderViewEntity() == p && !p.isPlayerSleeping() && !p.isSpectator();
    }

    private boolean canShow() { return cur != null && !broken && shownKnife != null && firstPerson(); }

    /** O modelo da espada so some quando a faca realmente pode ser desenhada no lugar. */
    boolean hidesSword() { return canShow(); }

    private java.lang.reflect.Field handItem; private boolean noHandItem;

    /** Espada na mao, ou ainda descendo na animacao de troca do jogo. */
    boolean replacesHand() { return hidesSword() && !mc.gameSettings.hideGUI && (isSword(mc.thePlayer.getHeldItem()) || isSword(rendererItem())); }

    private ItemStack rendererItem() {
        if (noHandItem) return null;
        try {
            if (handItem == null) handItem = net.minecraftforge.fml.relauncher.ReflectionHelper.findField(net.minecraft.client.renderer.ItemRenderer.class, "itemToRender", "field_78453_b");
            return (ItemStack) handItem.get(mc.getItemRenderer());
        } catch (Exception e) { noHandItem = true; ButterflyKnifeMod.LOG.warn("Item em troca nao pode ser lido", e); return null; }
    }

    /** O que o jogo desenha junto com a mao e precisa continuar: fogo, agua e bloco na frente dos olhos. */
    void overlays(float pt) {
        GlStateManager.clear(GL11.GL_DEPTH_BUFFER_BIT);
        GlStateManager.matrixMode(GL11.GL_PROJECTION); GlStateManager.pushMatrix(); GlStateManager.loadIdentity();
        org.lwjgl.util.glu.Project.gluPerspective(70, (float) mc.displayWidth / mc.displayHeight, .05f, 512);
        GlStateManager.matrixMode(GL11.GL_MODELVIEW); GlStateManager.pushMatrix(); GlStateManager.loadIdentity();
        mc.getItemRenderer().renderOverlays(pt);
        GlStateManager.matrixMode(GL11.GL_PROJECTION); GlStateManager.popMatrix();
        GlStateManager.matrixMode(GL11.GL_MODELVIEW); GlStateManager.popMatrix();
    }

    /** Item novo na mao: saca. Compara posicao e tipo, para desgaste e encantamento nao repetirem o saque. */
    private boolean track(double now) {
        EntityPlayerSP p = mc.thePlayer; ItemStack h = p.getHeldItem(); Item it = isSword(h) ? h.getItem() : null; int slot = p.inventory.currentItem;
        if (it != null && (it != lastItem || slot != lastSlot || mc.theWorld != lastWorld)) { anim.draw(cur.lib.knives.get(shownKnife), now); lastSwinging = p.isSwingInProgress; lastSwing = p.swingProgressInt; }
        lastItem = it; lastSlot = slot; lastWorld = mc.theWorld;
        return it != null;
    }

    void tick() {
        if (mc.thePlayer == null || !canShow() || !isSword(mc.thePlayer.getHeldItem())) hush();
        if (mc.thePlayer == null || !canShow()) return;
        double now = time(); EntityPlayerSP p = mc.thePlayer;
        if (track(now)) {
            if (mc.currentScreen != null) anim.stopInspect(now);
            anim.block(p.isBlocking(), now);
            if (p.isSwingInProgress && (!lastSwinging || p.swingProgressInt < lastSwing)) {
                anim.attack(now); if (mc.objectMouseOver != null && mc.objectMouseOver.entityHit != null) hit(mc.objectMouseOver.entityHit);      // reserva, se o cliente nao avisar o golpe ao Forge
            }
        }
        lastSwinging = p.isSwingInProgress; lastSwing = p.swingProgressInt;
        fall = M.lerp(fall, M.clamp((float) -p.motionY - (p.onGround ? .0784f : 0), -.5f, .9f), .35f);
    }

    // ------------------------------------------------------------ desenho

    void render(float pt) { draw(pt); SwordModel.hide(hidesSword(), false); }

    private void draw(float pt) {
        double now = time(); float dt = M.clamp((float) (now - lastTime), 0, .1f); lastTime = now;
        try {
            if (!refresh(now)) return;
            lightTex = lightmap();
            if (!firstPerson()) return;
            if (!track(now) || mc.gameSettings.hideGUI) return;
            if (mc.currentScreen != null) anim.stopInspect(now);
            EntityPlayerSP p = mc.thePlayer; Gfx.Frame f = frame;
            f.knife = anim.knife(); f.time = now; f.effects = cfg.on("effects"); f.trail = trail; f.glove = readyGlove(); f.tint = f.glove == null ? null : tint(); counter(f); anim.gloved(f.glove != null, now); f.pose = trail.advance(anim, now, f.effects); sound();
            float yaw = p.prevRotationYaw + (p.rotationYaw - p.prevRotationYaw) * pt, pitch = p.prevRotationPitch + (p.rotationPitch - p.prevRotationPitch) * pt;
            f.root = motion(p, pt, dt, yaw, pitch); f.viewToWorld = camera(yaw, pitch);

            int b = p.getBrightnessForRender(pt); float tu = ((b & 65535) + 8) / 256f, tv = ((b >> 16 & 65535) + 8) / 256f, k = freshLight ? 1 : 1 - (float) Math.exp(-dt * 9);
            lu += (tu - lu) * k; lv += (tv - lv) * k; freshLight = false; f.lightU = lu; f.lightV = lv;
            f.lightmapTex = lightTex;

            ResourceLocation sk = p.getLocationSkin(); ITextureObject t = mc.getTextureManager().getTexture(sk);
            if (t == null) { mc.getTextureManager().bindTexture(sk); t = mc.getTextureManager().getTexture(sk); }
            f.skinTex = t == null ? 0 : t.getGlTextureId(); f.slim = "slim".equals(p.getSkinType());
            f.showArm = !p.isInvisible() && !"false".equals(cfg.get("arm", "true")); f.showSleeve = p.isWearing(EnumPlayerModelParts.RIGHT_SLEEVE);
            cur.gfx.render(f, shownSkin);
        } catch (Throwable e) {
            broken = true; ButterflyKnifeMod.LOG.error("Erro ao desenhar a faca; voltando a espada normal ate a proxima recarga (F3+T)", e);
        }
    }

    /** Som da animacao que acabou de comecar. So neste cliente: nenhum pacote, ninguem mais ouve. */
    private void sound() {
        if (heard == anim.plays()) return; heard = anim.plays(); hush();
        Effects.Sound s = anim.knife().fx == null || !cfg.on("sounds") ? null : anim.knife().fx.sounds.get(anim.state());
        if (s != null) mc.getSoundHandler().playSound(playing = net.minecraft.client.audio.PositionedSoundRecord.create(new ResourceLocation(ButterflyKnifeMod.MODID, s.name), s.pitch));
    }

    private void hush() { if (playing != null) { mc.getSoundHandler().stopSound(playing); playing = null; } }

    /** Terceira pessoa e boneco do inventario: so a faca. Tamanho exagerado, como tudo que o jogo poe na mao. */
    boolean showsHeld() { return cur != null && !broken && shownKnife != null && !mc.thePlayer.isSpectator() && isSword(mc.thePlayer.getHeldItem()); }

    void renderHeld(net.minecraft.client.entity.AbstractClientPlayer p, float pt) {
        try {
            KnifeDef k = cur.lib.knives.get(shownKnife); Gfx.Frame f = new Gfx.Frame(); f.knife = k; f.pose = k.held(); f.showArm = false; f.time = time(); f.effects = cfg.on("effects"); counter(f);
            float[] mv = matrix(GL11.GL_MODELVIEW_MATRIX), pr = matrix(GL11.GL_PROJECTION_MATRIX);
            boolean gui = pr[15] == 1;
            if (gui) { float[] s = M.identity(); s[5] = -1; mv = M.mul(s, mv); pr = M.mul(pr, s); }          // nas telas o Y e invertido
            float px = 1 / 16f, z = view("heldScale") * px, a = (float) Math.toRadians(view("heldTilt")), c = MathHelper.cos(a), s = MathHelper.sin(a);
            // mao: X = costas da mao (para fora), Y = lamina (para a frente), Z = antebraco (para cima)
            f.root = M.mul(mv, new float[] {-z, 0, 0, 0, 0, -s * z, -c * z, 0, 0, -c * z, s * z, 0, ("slim".equals(p.getSkinType()) ? -.5f : -1) * px, 9 * px, 0, 1});
            net.minecraft.client.renderer.entity.RenderManager r = mc.getRenderManager();
            f.viewToWorld = gui ? camera(0, 0) : camera(r.playerViewY, mc.gameSettings.thirdPersonView == 2 ? -p.rotationPitch : p.rotationPitch);
            int b = p.getBrightnessForRender(pt); f.lightU = gui ? 248 / 256f : ((b & 65535) + 8) / 256f; f.lightV = gui ? 248 / 256f : ((b >> 16 & 65535) + 8) / 256f; f.lightmapTex = lightTex;
            if (p.hurtTime > 0) f.g = f.b = .55f;
            cur.gfx.renderInPlace(f, shownSkin, pr);
        } catch (Throwable e) {
            broken = true; ButterflyKnifeMod.LOG.error("Erro ao desenhar a faca em terceira pessoa; voltando a espada normal ate a proxima recarga (F3+T)", e);
        }
    }

    private static float[] matrix(int what) { COLOR.clear(); GL11.glGetFloat(what, COLOR); float[] m = new float[16]; COLOR.get(m); return m; }

    private int lightTex;

    /** Textura de luz do proprio jogo: noite, tochas, gama e visao noturna ja vem incluidos. */
    private static final java.nio.FloatBuffer COLOR = org.lwjgl.BufferUtils.createFloatBuffer(16);
    private int lightmap() {
        COLOR.clear(); GL11.glGetFloat(GL11.GL_CURRENT_COLOR, COLOR);      // enable/disableLightmap mudam a cor atual
        mc.entityRenderer.enableLightmap();
        GlStateManager.setActiveTexture(OpenGlHelper.lightmapTexUnit); int id = GL11.glGetInteger(GL11.GL_TEXTURE_BINDING_2D);
        GlStateManager.setActiveTexture(OpenGlHelper.defaultTexUnit); mc.entityRenderer.disableLightmap();
        GlStateManager.color(COLOR.get(0), COLOR.get(1), COLOR.get(2), COLOR.get(3));
        return id;
    }

    private float[] motion(EntityPlayerSP p, float pt, float dt, float yaw, float pitch) {
        float dy = MathHelper.wrapAngleTo180_float(yaw - prevYaw), dp = pitch - prevPitch; prevYaw = yaw; prevPitch = pitch;
        if (Math.abs(dy) > 60) dy = 0;                       // teletransporte
        float decay = (float) Math.exp(-dt * 11);
        lagYaw = M.clamp((lagYaw + dy) * decay, -22, 22); lagPitch = M.clamp((lagPitch + dp) * decay, -16, 16);
        float sway = view("sway"), bob = mc.gameSettings.viewBobbing ? view("bob") : 0;
        float step = p.distanceWalkedModified - p.prevDistanceWalkedModified, d = -(p.distanceWalkedModified + step * pt), amp = (p.prevCameraYaw + (p.cameraYaw - p.prevCameraYaw) * pt) * bob;
        float s = MathHelper.sin(d * (float) Math.PI), c = Math.abs(MathHelper.cos(d * (float) Math.PI));
        float hurt = p.hurtTime - pt, roll = 0;
        if (hurt > 0 && p.maxHurtTime > 0) { hurt /= p.maxHurtTime; roll = -MathHelper.sin(hurt * hurt * hurt * hurt * (float) Math.PI) * 7; }
        float[] q = M.qEuler(lagPitch * .16f * sway, lagYaw * .20f * sway, roll + s * amp * 9 - lagYaw * .10f * sway);
        return M.rigid(q, 0, s * amp * 11, -c * amp * 12 + fall * 1.5f, 0);
    }

    private float view(String k) { return cur.lib.view.has(k) ? cur.lib.view.get(k).getAsFloat() : 1; }

    private static float[] camera(float yaw, float pitch) {
        float y = (float) Math.toRadians(yaw), p = (float) Math.toRadians(pitch), sy = MathHelper.sin(y), cy = MathHelper.cos(y), sp = MathHelper.sin(p), cp = MathHelper.cos(p);
        float[] f = {-sy * cp, -sp, cy * cp}, x = {-cy, 0, -sy}, u = M.cross(x, f);
        return new float[] {x[0], x[1], x[2], u[0], u[1], u[2], -f[0], -f[1], -f[2]};
    }

    // para o teste automatico
    public String state() { return anim.state(); }
    public Animator animator() { return anim; }
    public boolean sounding() { return playing != null && mc.getSoundHandler().isSoundPlaying(playing); }
    public int trailSize() { return trail.size(); }
    /** Intensidade de um efeito agora; 0 quando a faca nao tem efeitos. */
    public float effect(int i) { return anim.knife() == null || anim.knife().fx == null ? 0 : anim.knife().fx.level(anim.pose(), i); }
    public String shown() { return shownKnife + "/" + shownSkin; }
    public String gloveShown() { return shownGlove == null ? "none" : shownGlove + "/" + tint().id; }
    public int killsShown() { return frame.kills; }
    public float killPulse() { return frame.pulse; }
    public boolean isReady() { return canShow(); }
    public boolean isBroken() { return broken; }
}
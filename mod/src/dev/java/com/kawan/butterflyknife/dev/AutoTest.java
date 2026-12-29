package com.kawan.butterflyknife.dev;

import com.kawan.butterflyknife.ButterflyKnifeMod;
import com.kawan.butterflyknife.KnifeView;
import java.io.File;
import java.nio.ByteBuffer;
import java.nio.FloatBuffer;
import java.nio.IntBuffer;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import net.minecraft.block.Block;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiChat;
import net.minecraft.client.gui.GuiMainMenu;
import net.minecraft.client.gui.inventory.GuiInventory;
import net.minecraft.client.settings.KeyBinding;
import net.minecraft.init.Items;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.util.ScreenShotHelper;
import net.minecraft.world.WorldSettings;
import net.minecraft.world.WorldType;
import net.minecraftforge.client.event.RenderWorldLastEvent;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.common.event.FMLInitializationEvent;
import net.minecraftforge.fml.common.eventhandler.EventPriority;
import net.minecraftforge.fml.common.eventhandler.SubscribeEvent;
import net.minecraftforge.fml.common.gameevent.TickEvent;
import org.lwjgl.BufferUtils;
import org.lwjgl.opengl.GL11;
import org.lwjgl.opengl.GL13;
import org.lwjgl.opengl.GL15;
import org.lwjgl.opengl.GL20;
import org.lwjgl.opengl.GL30;

/** Roteiro automatico dentro do jogo de desenvolvimento. Nao entra no jar do mod. */
@Mod(modid = "bkautotest", version = "1", dependencies = "after:butterflyknife", clientSideOnly = true)
public class AutoTest {
    private final Minecraft mc = Minecraft.getMinecraft(); private final List<Step> steps = new ArrayList<Step>();
    private int at; private double due; private boolean started; private int ok, fail; private Object[] before; private int diffs, frames; private double cost; private long t0;
    private double fpsStart; private int fpsFrames;

    private boolean side; private int drawn;
    @SubscribeEvent public void turn(net.minecraftforge.client.event.RenderPlayerEvent.Pre e) { drawn++; if (side) { e.entityPlayer.renderYawOffset = e.entityPlayer.prevRenderYawOffset = e.entityPlayer.rotationYaw - 65; } }

    private interface Act { void run() throws Exception; }
    private static final class Step { double wait; String name; Act act; Step(double w, String n, Act a) { wait = w; name = n; act = a; } }

    @Mod.EventHandler public void init(FMLInitializationEvent e) { MinecraftForge.EVENT_BUS.register(this); script(); }

    private static double now() { return System.nanoTime() / 1e9; }
    private KnifeView v() { return ButterflyKnifeMod.view; }
    private void log(String s) { System.out.println("[TESTE] " + s); }
    private void check(String what, boolean good) { if (good) ok++; else fail++; log((good ? "ok    " : "FALHA ") + what); }
    private void add(double wait, String n, Act a) { steps.add(new Step(wait, n, a)); }

    private void cmd(String c) { mc.thePlayer.sendChatMessage(c); }
    private void key(int code) throws Exception { java.lang.reflect.Method m = ButterflyKnifeMod.class.getDeclaredMethod("press", int.class); m.setAccessible(true); m.invoke(net.minecraftforge.fml.common.Loader.instance().getIndexedModList().get("butterflyknife").getMod(), code); }
    private void click() { KeyBinding.onTick(mc.gameSettings.keyBindAttack.getKeyCode()); }
    private void use(boolean b) { KeyBinding.setKeyBindState(mc.gameSettings.keyBindUseItem.getKeyCode(), b); if (b) KeyBinding.onTick(mc.gameSettings.keyBindUseItem.getKeyCode()); }
    private void slot(int i) { mc.thePlayer.inventory.currentItem = i; }
    private void shot(double wait, final String n) { add(wait, "print " + n, new Act() { public void run() { ScreenShotHelper.saveScreenshot(mc.mcDataDir, n + ".png", mc.displayWidth, mc.displayHeight, mc.getFramebuffer()); } }); }
    private void state(double wait, final String s) { add(wait, "", new Act() { public void run() { check("estado " + s + " (atual: " + v().state() + ")", v().state().equals(s)); } }); }

    /** BK_PARTE: 1 = funcoes gerais, 2 = efeitos e sons, 4 = imagens das facas novas, 5 = luvas, contador e skins, 6 = imagens das luvas e do contador, 3 = FPS (sozinho no computador); sem valor = tudo. */
    private static final String PART = System.getenv("BK_PARTE");
    private static boolean part(String p) { return PART == null || PART.equals(p); }

    /** O jogo so desenha quem esta na lista de entidades do chunk. */
    private boolean listed() {
        boolean in = false; for (Object l : mc.theWorld.getChunkFromBlockCoords(new net.minecraft.util.BlockPos(mc.thePlayer)).getEntityLists()) in |= ((java.util.Collection<?>) l).contains(mc.thePlayer);
        return in;
    }
    private void listed(String when) { log("jogador na lista do chunk (" + when + "): " + listed() + ", addedToChunk " + mc.thePlayer.addedToChunk + ", chunk " + mc.thePlayer.chunkCoordX + "," + mc.thePlayer.chunkCoordZ); }

    private void script() {
        prepare(); if (part("1")) general(); if (part("5")) extras(); if (part("6")) gallery(); if (part("4")) images(); if (part("2")) claws(); if (part("3")) speed();
        add(.2, "", new Act() { public void run() { check("estado do OpenGL intacto (" + diffs + " quadros com diferenca)", diffs == 0); check("sem erro do OpenGL", GL11.glGetError() == 0); check("mod sem erro de desenho", !v().isBroken()); log("FIM ok=" + ok + " falhas=" + fail); mc.shutdown(); } });
    }

    private void prepare() {
        add(3, "preparo", new Act() { public void run() { listed("ao entrar, antes de qualquer comando");
            cmd("/gamerule doDaylightCycle false"); cmd("/gamerule doMobSpawning false"); cmd("/time set 5000"); cmd("/weather clear"); cmd("/tp @p 0.5 4.2 0.5 35 4"); }}); add(3, "cenario", new Act() { public void run() {
            cmd("/fill -4 3 -4 4 3 4 minecraft:planks"); cmd("/fill -14 3 14 -4 8 16 minecraft:brick_block"); cmd("/setblock -3 4 5 minecraft:torch");
            Item[] it = {Items.diamond_sword, Items.iron_sword, Items.stone_pickaxe, Items.golden_sword}; for (int i = 0; i < it.length; i++) cmd("/replaceitem entity @p slot.hotbar." + i + " " + Item.itemRegistry.getNameForObject(it[i]));
        }});
        add(1, "", new Act() { public void run() { listed("cenario pronto"); } });
        // mundo reaproveitado: o jogador pode entrar fora da lista; ir a outro chunk e voltar o registra de novo
        add(.1, "", new Act() { public void run() { if (!listed()) cmd("/tp @p 40.5 4.2 0.5 35 4"); } });
        add(1.5, "", new Act() { public void run() { if (mc.thePlayer.posX > 20) { listed("em outro chunk"); cmd("/tp @p 0.5 4.2 0.5 35 4"); } } });
        add(1.5, "", new Act() { public void run() { listed("inicio do teste"); } });
    }

    private void general() {
        add(.1, "comeca na butterfly", new Act() { public void run() throws Exception { set("knife", "butterfly"); } });
        add(1.5, "mao vazia", new Act() { public void run() { slot(5); } });
        shot(.8, "01_mao_vazia");
        add(.2, "saque", new Act() { public void run() { check("facas carregadas", v().isReady()); slot(0); } });
        state(.12, "draw"); shot(.30, "02_saque"); state(1.2, "idle"); shot(.3, "03_parada");
        add(.1, "F", new Act() { public void run() throws Exception { key(33); } });
        state(.15, "inspect"); shot(.25, "04_inspecao_a"); shot(.7, "05_inspecao_b"); shot(1.2, "06_inspecao_c");
        add(.1, "ataque durante a inspecao", new Act() { public void run() { click(); } });
        add(.12, "", new Act() { public void run() { check("ataque interrompe a inspecao (" + v().state() + ")", v().state().startsWith("attack")); } });
        shot(.04, "07_ataque"); state(.8, "idle");
        add(.1, "dois cliques", new Act() { public void run() { click(); } });
        final String[] first = {""};
        add(.1, "", new Act() { public void run() { first[0] = v().state(); } });
        add(.35, "", new Act() { public void run() { click(); } });
        add(.12, "", new Act() { public void run() { check("ataques alternam (" + first[0] + " / " + v().state() + ")", v().state().startsWith("attack") && !v().state().equals(first[0])); } });
        shot(.03, "08_ataque2");
        add(.9, "inspecao e bloqueio", new Act() { public void run() throws Exception { key(33); } });
        add(.5, "", new Act() { public void run() { use(true); } });
        state(.35, "block"); shot(.25, "09_bloqueio");
        add(.1, "", new Act() { public void run() { check("jogador bloqueando de verdade", mc.thePlayer.isBlocking()); use(false); } });
        state(.4, "idle");
        add(.1, "inspecao e troca de item", new Act() { public void run() throws Exception { key(33); } });
        add(.6, "", new Act() { public void run() { slot(1); } });
        state(.12, "draw");
        add(1.4, "", new Act() { public void run() throws Exception { key(33); } });
        add(.5, "inspecao e item que nao e espada", new Act() { public void run() { slot(2); } });
        shot(.7, "10_picareta");
        add(.1, "", new Act() { public void run() { slot(3); } });
        state(.12, "draw");
        add(1.4, "inspecao e menu", new Act() { public void run() throws Exception { key(33); } });
        add(.6, "", new Act() { public void run() { mc.displayGuiScreen(new GuiInventory(mc.thePlayer)); } });
        state(.3, "idle"); shot(.5, "11_inventario");
        add(.1, "", new Act() { public void run() { mc.thePlayer.closeScreen(); mc.displayGuiScreen(null); } });
        add(.3, "", new Act() { public void run() throws Exception { key(33); } });
        add(.4, "", new Act() { public void run() { mc.displayGuiScreen(new GuiChat()); } });
        state(.3, "idle");
        add(.1, "", new Act() { public void run() { mc.displayGuiScreen(null); } });
        // trocas de skin e de faca, com persistencia
        final List<String> order = new ArrayList<String>();
        for (int k = 0; k < 4; k++) {
            add(.05, "", new Act() { public void run() { order.add(v().shown().split("/")[0]); } });
            for (int s = 0; s < (k == 3 ? 1 : 13); s++) {
                final String n = "12_" + k + "_" + s;
                add(.1, "", new Act() { public void run() throws Exception { key(33); } });
                shot(k == 0 ? 2.4 : 1.4, n);
                add(.1, "", new Act() { public void run() throws Exception { log("mostrando " + v().shown()); key(34); } });
                add(1.3, "", new Act() { public void run() { mc.displayGuiScreen(new GuiChat()); } });
                add(.3, "", new Act() { public void run() { mc.displayGuiScreen(null); } });
            }
            add(.1, "V", new Act() { public void run() throws Exception { key(47); } });
            shot(1.8, "13_troca_" + k);
        }
        add(.1, "", new Act() { public void run() { check("V percorre as 4 facas " + order, order.equals(Arrays.asList("butterfly", "bayonet", "karambit", "eclipse"))); } });
        add(.1, "", new Act() { public void run() throws Exception {
            String c = new String(java.nio.file.Files.readAllBytes(new File(mc.mcDataDir, "config/butterflyknife.properties").toPath()), "ISO-8859-1");
            check("escolhas gravadas", c.contains("knife=butterfly") && c.contains("skin.bayonet=steel") && c.contains("skin.karambit=steel")); check("opcoes effects e sounds no arquivo", c.contains("effects=true") && c.contains("sounds=true"));
        } });
        // luz
        add(.2, "noite", new Act() { public void run() { cmd("/time set 18000"); } }); shot(2.2, "14_noite");
        add(.2, "caverna", new Act() { public void run() { cmd("/fill -2 3 -2 2 7 2 minecraft:stone 0 hollow"); } }); shot(2.0, "15_escuro");
        add(.2, "tocha", new Act() { public void run() { cmd("/setblock 1 4 1 minecraft:torch"); } }); shot(2.0, "16_tocha");
        add(.2, "dia", new Act() { public void run() { cmd("/fill -2 4 -2 2 7 2 minecraft:air"); cmd("/time set 5000"); } });
        add(1.5, "terceira pessoa", new Act() { public void run() { mc.gameSettings.thirdPersonView = 2;
            listed("terceira pessoa"); drawn = 0; } });
        add(.5, "", new Act() { public void run() { check("jogador desenhado em terceira pessoa (" + drawn + ")", drawn > 0); } }); shot(.6, "17_terceira_pessoa");
        add(.1, "lado", new Act() { public void run() { side = true; } }); shot(.4, "17a_lado"); add(.1, "", new Act() { public void run() { side = false; } });
        add(.1, "costas", new Act() { public void run() { mc.gameSettings.thirdPersonView = 1; mc.thePlayer.rotationYaw += 0; } }); shot(.6, "17b_costas");
        add(.1, "agachado", new Act() { public void run() { mc.gameSettings.thirdPersonView = 2; KeyBinding.setKeyBindState(mc.gameSettings.keyBindSneak.getKeyCode(), true); } }); shot(.6, "17c_agachado");
        add(.1, "", new Act() { public void run() { KeyBinding.setKeyBindState(mc.gameSettings.keyBindSneak.getKeyCode(), false); use(true); } }); shot(.5, "17d_bloqueio");
        add(.1, "", new Act() { public void run() { use(false); check("terceira pessoa sem erro", !v().isBroken()); } });
        add(.1, "", new Act() { public void run() { mc.gameSettings.thirdPersonView = 0; mc.gameSettings.hideGUI = true; } }); shot(.6, "18_f1");
        add(.1, "", new Act() { public void run() { mc.gameSettings.hideGUI = false; } });
        add(.1, "fogo e agua", new Act() { public void run() { cmd("/setblock 0 4 0 minecraft:lava"); } }); shot(.7, "18b_fogo");
        add(.1, "", new Act() { public void run() { cmd("/setblock 0 4 0 minecraft:air"); cmd("/fill -1 4 -1 1 6 1 minecraft:water"); } }); shot(.6, "18c_agua");
        add(.1, "", new Act() { public void run() { cmd("/fill -4 4 -4 4 7 4 minecraft:air"); cmd("/effect @p instant_health 1 5"); } });
        // recarga com o jogo aberto
        add(.2, "F3+T", new Act() { public void run() { mc.refreshResources(); } });
        add(6, "", new Act() { public void run() { check("faca volta depois da recarga", v().isReady()); } }); shot(.3, "19_apos_recarga");
    }

    private Object field(Object o, String n) throws Exception { java.lang.reflect.Field f = o.getClass().getDeclaredField(n); f.setAccessible(true); return f.get(o); }
    private void set(String k, String val) throws Exception {
        Object c = field(v(), "cfg"); java.lang.reflect.Method m = c.getClass().getDeclaredMethod("set", String.class, String.class); m.setAccessible(true); m.invoke(c, k, val);
        if (k.equals("knife")) { java.lang.reflect.Field f = KnifeView.class.getDeclaredField("knifeId"); f.setAccessible(true); f.set(v(), val); }
    }
    private void use(final String knife) {
        add(.1, "faca " + knife, new Act() { public void run() throws Exception { slot(0); set("knife", knife); } });
        add(1.6, "", new Act() { public void run() { check("faca na tela: " + v().shown(), v().shown().startsWith(knife + "/")); } });
    }
    private void press(double wait, final int code) { add(wait, "", new Act() { public void run() throws Exception { key(code); } }); }
    private String fx() { return String.format("halo %.2f particulas %.2f rastro %d", v().effect(5), v().effect(4), v().trailSize()); }
    private void clean(double wait, final String after) { add(wait, "", new Act() { public void run() { check("sem sobras de efeito apos " + after + " (" + fx() + "), estado " + v().state(), v().effect(5) < .01 && v().effect(4) < .01 && !v().state().equals("inspect")); } }); }
    /** Leva a inspecao ate o ponto alto do halo. */
    private void peak(final String why) {
        press(1.2, 33); add(4.25, "ponto alto, depois " + why, new Act() { public void run() { check("halo e particulas no ponto alto (" + fx() + ")", v().effect(5) > .8f && v().effect(4) > .7f); } });
    }

    private String bar() throws Exception { return String.valueOf(net.minecraftforge.fml.relauncher.ReflectionHelper.findField(net.minecraft.client.gui.GuiIngame.class, "recordPlaying", "field_73838_g").get(mc.ingameGUI)).replaceAll("\u00a7.", ""); }
    private int total(String k) { return v().kills().total(k); }
    private void say(String s, int type) { MinecraftForge.EVENT_BUS.post(new net.minecraftforge.client.event.ClientChatReceivedEvent((byte) type, new net.minecraft.util.ChatComponentText(s))); }
    private net.minecraft.client.entity.EntityOtherPlayerMP dummy;
    private String me() { return mc.thePlayer.getName(); }
    private String file(String n) throws Exception { return new String(java.nio.file.Files.readAllBytes(new File(mc.mcDataDir, "config/" + n).toPath()), "ISO-8859-1"); }
    private void counted(double wait, final String msg, final int type, final int more) { add(wait, "", new Act() { public void run() { int a = total("butterfly"); say(msg.replace("@", me()), type); check((more == 1 ? "conta: " : "nao conta: ") + msg, total("butterfly") == a + more); } }); }

    /** Luvas, contador e ordem das skins: teclas, gravacao e mensagens do chat. */
    private void extras() {
        add(.1, "", new Act() { public void run() throws Exception { slot(0); set("knife", "butterfly"); set("glove", "none"); set("gloveColor", "red"); set("counter", "true"); set("counterDebug", "false"); v().kills().reset(Arrays.asList("butterfly", "bayonet", "karambit", "eclipse")); } });
        add(2, "tecla U", new Act() { public void run() { check("sem luvas no comeco", v().gloveShown().equals("none")); } });
        final String[] g = {"sport", "moto", "wraps"}, c = {"white", "black", "blue", "red"};
        for (int i = 0; i < 3; i++) { final int n = i; press(.1, 22); add(1.5, "", new Act() { public void run() throws Exception { check("U: " + v().gloveShown() + " '" + bar() + "'", v().gloveShown().equals(g[n] + "/red")); } }); shot(.1, "40_luva_" + g[i]); }
        for (int i = 0; i < 4; i++) { final int n = i; press(.1, 51); add(.3, "", new Act() { public void run() throws Exception { check("virgula: " + v().gloveShown(), v().gloveShown().equals("wraps/" + c[n]) && file("butterflyknife.properties").contains("gloveColor=" + c[n])); } }); shot(.1, "41_cor_" + c[i]); }
        press(.1, 22); add(.3, "", new Act() { public void run() throws Exception { check("U volta para sem luvas '" + bar() + "'", v().gloveShown().equals("none") && file("butterflyknife.properties").contains("glove=none")); } });
        // skins: ida, volta e texto
        add(.2, "G e Shift+G", new Act() { public void run() throws Exception { set("skin.butterfly", "steel"); v().nextSkin(false); check("G avanca: '" + bar() + "'", bar().matches(".+ \\d+/13")); } });
        add(1.5, "", new Act() { public void run() throws Exception { check("mostrada " + v().shown(), !v().shown().equals("butterfly/steel")); v().nextSkin(true); } });
        add(1.5, "", new Act() { public void run() throws Exception { check("Shift+G volta: " + v().shown() + " '" + bar() + "'", v().shown().equals("butterfly/steel")); } });
        // contador
        final String v1 = "Vitima1 morreu para @.";
        counted(.1, v1, 0, 0);
        add(.1, "golpe em outro jogador", new Act() { public void run() {
            dummy = new net.minecraft.client.entity.EntityOtherPlayerMP(mc.theWorld, new com.mojang.authlib.GameProfile(java.util.UUID.randomUUID(), "Vitima1")); dummy.setPosition(mc.thePlayer.posX, mc.thePlayer.posY, mc.thePlayer.posZ + 2); mc.theWorld.addEntityToWorld(-77, dummy); mc.playerController.attackEntity(mc.thePlayer, dummy); } });
        counted(.3, v1, 0, 1); add(.02, "", new Act() { public void run() { check("numero e pulso na hora (" + v().killsShown() + ", " + v().killPulse() + ")", v().killsShown() == total("butterfly") && v().killPulse() > .5f); } });
        shot(.05, "42_pulso");
        counted(.1, v1 + " KILL FINAL!", 0, 1); counted(.1, "Vitima1 morreu no void para @.", 1, 1); counted(.1, "\u00a7cVitima1 \u00a77morreu no void para \u00a7a@\u00a77. \u00a7lKILL FINAL!", 0, 1);
        counted(.1, "Vitima1 morreu para OutroJogador.", 0, 0); counted(.1, "[VIP] Bob: Vitima1 morreu para @.", 0, 0); counted(.1, v1, 2, 0); counted(.1, "@ morreu para Vitima1.", 0, 0);
        final int[] was = {0}; add(.1, "", new Act() { public void run() { was[0] = total("butterfly"); mc.thePlayer.sendChatMessage("Vitima1 morreu para " + me() + "."); } });      // passa pelo chat de verdade
        add(1, "", new Act() { public void run() { check("mensagem forjada no chat nao conta", total("butterfly") == was[0] && was[0] == 4); } });
        add(.1, "golpe com picareta", new Act() { public void run() { slot(2); } }); add(.3, "", new Act() { public void run() { dummy.setPosition(0, 90, 0); net.minecraft.client.entity.EntityOtherPlayerMP d = new net.minecraft.client.entity.EntityOtherPlayerMP(mc.theWorld, new com.mojang.authlib.GameProfile(java.util.UUID.randomUUID(), "picareta1")); mc.playerController.attackEntity(mc.thePlayer, d); int a = total("butterfly"); say("picareta1 morreu para " + me() + ".", 0); check("golpe sem espada nao conta", total("butterfly") == a); slot(0); } });
        press(.3, 47); add(1.6, "outra faca", new Act() { public void run() { int a = total("bayonet"); mc.playerController.attackEntity(mc.thePlayer, dummy); say("Vitima1 morreu para " + me() + ".", 0); check("total separado por faca", total("bayonet") == a + 1 && total("butterfly") == 4); v().nextSkin(false); } });
        add(1.5, "", new Act() { public void run() throws Exception { check("trocar de skin mantem o total", total("bayonet") == 1 && v().killsShown() == 1); v().kills().flush(); check("total gravado", file("butterflyknife-kills.properties").contains("butterfly=4") && file("butterflyknife-kills.properties").contains("bayonet=1")); } });
        press(.1, 52); add(.4, "", new Act() { public void run() { check("ponto abre as opcoes", mc.currentScreen != null && mc.currentScreen.getClass().getSimpleName().equals("CounterScreen")); } }); shot(.2, "43_opcoes");
        add(.1, "", new Act() { public void run() throws Exception { button(1); check("zerar pede confirmacao", mc.currentScreen instanceof net.minecraft.client.gui.GuiYesNo && total("bayonet") == 1); } }); shot(.3, "44_confirmar");
        add(.1, "", new Act() { public void run() throws Exception { button(1); check("nao: mantem", total("bayonet") == 1); button(1); button(0); check("sim: zera so esta faca", total("bayonet") == 0 && total("butterfly") == 4); button(0); } });
        add(.3, "", new Act() { public void run() throws Exception { button(4); int a = total("bayonet"); mc.playerController.attackEntity(mc.thePlayer, dummy); say("Vitima1 morreu para " + me() + ".", 0); check("desligado nao conta nem aparece", total("bayonet") == a); } });
        add(.3, "", new Act() { public void run() throws Exception { check("desligado nao aparece", v().killsShown() < 0); set("counter", "true"); mc.theWorld.removeEntityFromWorld(-77); set("skin.butterfly", "steel"); set("skin.bayonet", "steel"); set("knife", "butterfly"); } });
    }

    /** Aperta um botao da tela aberta. */
    private void button(int id) throws Exception {
        net.minecraft.client.gui.GuiScreen s = mc.currentScreen; List<?> l = (List<?>) net.minecraftforge.fml.relauncher.ReflectionHelper.findField(net.minecraft.client.gui.GuiScreen.class, "buttonList", "field_146292_n").get(s);
        for (Object o : l) if (((net.minecraft.client.gui.GuiButton) o).id == id) { java.lang.reflect.Method m = net.minecraftforge.fml.relauncher.ReflectionHelper.findMethod((Class<net.minecraft.client.gui.GuiScreen>) (Class<?>) s.getClass(), s, new String[] {"actionPerformed", "func_146284_a"}, net.minecraft.client.gui.GuiButton.class); m.invoke(s, o); return; }
        throw new IllegalStateException("botao " + id);
    }

    /** Luvas e contador no jogo de verdade, de dia e de noite. */
    private void gallery() {
        final String[] knives = {"butterfly", "bayonet", "karambit", "eclipse"}, g = {"sport", "moto", "wraps"}, c = {"red", "white", "black", "blue"}; final double[] at = {2.4, 1.2, 1.4, 1.4};
        for (final String light : new String[] {"dia", "noite"}) {
            add(.1, light, new Act() { public void run() { cmd("/time set " + (light.equals("dia") ? 5000 : 18000)); } });
            for (int k = 0; k < 4; k++) for (int i = 0; i < 3; i++) {
                final String kn = knives[k], gl = g[i], co = c[(k + i) % 4]; final int n = new int[] {0, 47, 123456}[i];
                add(.1, "", new Act() { public void run() throws Exception { slot(0); set("knife", kn); set("glove", gl); set("gloveColor", co); v().kills().set(kn, n); } });
                shot(2.2, "50_" + light + "_" + kn + "_" + gl); press(.1, 33); shot(at[k], "51_" + light + "_" + kn + "_" + gl); add(.1, "", new Act() { public void run() { click(); } });
            }
        }
        add(.1, "", new Act() { public void run() throws Exception { cmd("/time set 5000"); set("knife", "butterfly"); set("glove", "none"); set("gloveColor", "red"); v().kills().reset(Arrays.asList(knives)); } });
    }

    private void images() {
        for (final String k : new String[] {"karambit", "eclipse"}) {
            use(k); add(.1, "dia", new Act() { public void run() { cmd("/time set 5000"); } });
            for (final String light : new String[] {"dia", "noite"}) {
                if (light.equals("noite")) add(.2, "noite", new Act() { public void run() { cmd("/time set 18000"); } });
                shot(1.6, "20_" + k + "_" + light + "_parada");
                press(.1, 33); double[] at = k.equals("karambit") ? new double[] {.4, .8, 1.5, .9} : new double[] {.5, .9, 1.1, 1.8, .9};
                for (int i = 0; i < at.length; i++) shot(at[i], "21_" + k + "_" + light + "_insp" + i);
                add(2.6, "", new Act() { public void run() { click(); } }); shot(.11, "22_" + k + "_" + light + "_ataque");
                add(.6, "", new Act() { public void run() { use(true); } }); shot(.4, "23_" + k + "_" + light + "_bloqueio"); add(.05, "", new Act() { public void run() { use(false); } });
                add(.3, "terceira pessoa", new Act() { public void run() { mc.gameSettings.thirdPersonView = 2; } }); shot(.5, "24_" + k + "_" + light + "_frente");
                add(.05, "", new Act() { public void run() { side = true; } }); shot(.3, "25_" + k + "_" + light + "_lado");
                add(.05, "", new Act() { public void run() { side = false; mc.gameSettings.thirdPersonView = 1; } }); shot(.4, "26_" + k + "_" + light + "_costas");
                add(.05, "", new Act() { public void run() { mc.gameSettings.thirdPersonView = 0; mc.displayGuiScreen(new GuiInventory(mc.thePlayer)); } }); shot(.5, "27_" + k + "_" + light + "_inventario");
                add(.05, "", new Act() { public void run() { mc.thePlayer.closeScreen(); mc.displayGuiScreen(null); } });
            }
        }
    }

    private void claws() {
        use("eclipse"); press(.3, 34); add(.15, "G na Eclipse", new Act() { public void run() throws Exception {
            java.lang.reflect.Field f = net.minecraftforge.fml.relauncher.ReflectionHelper.findField(net.minecraft.client.gui.GuiIngame.class, "recordPlaying", "field_73838_g");
            check("G so mostra o nome: '" + f.get(mc.ingameGUI) + "', " + v().shown(), "Eclipse".equals(f.get(mc.ingameGUI)) && v().shown().equals("eclipse/eclipse") && v().state().equals("idle")); } });
        // som: so quando a animacao toca, e para junto com ela
        press(.3, 33); add(.5, "som", new Act() { public void run() { check("som da inspecao tocando", v().sounding()); click(); } });
        add(.15, "", new Act() { public void run() { check("som para com o ataque", !v().sounding()); check("rastro no ataque (" + fx() + ")", v().trailSize() > 5); } });
        add(.7, "", new Act() { public void run() { check("rastro sumiu (" + fx() + ")", v().trailSize() == 0); } });
        peak("ataque"); add(0, "", new Act() { public void run() { click(); } }); clean(.16, "ataque");
        peak("bloqueio"); add(0, "", new Act() { public void run() { use(true); } }); clean(.25, "bloqueio"); add(.05, "", new Act() { public void run() { use(false); } });
        peak("menu"); add(0, "", new Act() { public void run() { mc.displayGuiScreen(new GuiChat()); } }); clean(.35, "menu"); shot(0, "30_apos_menu"); add(.05, "", new Act() { public void run() { mc.displayGuiScreen(null); } });
        peak("outra espada"); add(0, "", new Act() { public void run() { slot(1); } }); clean(.12, "trocar de espada");
        peak("picareta"); add(0, "", new Act() { public void run() { slot(2); } }); shot(.1, "31_picareta");
        add(.1, "", new Act() { public void run() { check("som para ao guardar a faca", !v().sounding()); slot(0); } }); clean(.12, "voltar a faca");
        peak("outra faca"); press(0, 47); add(.8, "", new Act() { public void run() { check("sem efeitos na faca seguinte " + v().shown() + " (" + fx() + ")", v().shown().startsWith("butterfly") && v().effect(5) == 0 && v().trailSize() == 0); } });
        // opcoes desligadas
        use("eclipse"); add(.1, "effects=false, sounds=false", new Act() { public void run() throws Exception { set("effects", "false"); set("sounds", "false"); } });
        press(.2, 33); add(.4, "", new Act() { public void run() { check("sounds=false: sem som", !v().sounding()); } }); shot(3.85, "32_sem_efeitos");
        add(0, "", new Act() { public void run() { click(); } }); add(.12, "", new Act() { public void run() { check("effects=false: sem rastro", v().trailSize() == 0); } });
        add(.1, "", new Act() { public void run() throws Exception { set("effects", "true"); set("sounds", "true"); set("knife", "butterfly"); } });
    }

    /** Mesma cena, ida e volta (ABCD DCBA), para a variacao do computador nao favorecer nenhuma faca. */
    private void speed() {
        final String[] what = System.getenv("BK_LUVA") == null ? new String[] {"picareta", "butterfly", "bayonet", "karambit", "eclipse", "eclipse+inspecao", "butterfly+inspecao"} : new String[] {"picareta", "butterfly", "butterfly+sport", "butterfly+moto", "butterfly+wraps", "karambit+moto", "eclipse+moto", "butterfly+inspecao+moto"}; final java.util.Map<String, double[]> sum = new java.util.LinkedHashMap<String, double[]>();
        for (int i = 0; i < what.length * 2; i++) {
            final String w = what[i < what.length ? i : what.length * 2 - 1 - i]; final boolean insp = w.contains("inspecao"), pick = w.equals("picareta");
            add(.1, "", new Act() { public void run() throws Exception { slot(pick ? 2 : 0); if (!pick) set("knife", w.split("\\+")[0]); set("glove", w.matches(".*(sport|moto|wraps)") ? w.substring(w.lastIndexOf('+') + 1) : "none"); } });
            add(1.8, "", new Act() { public void run() throws Exception { if (insp) key(33); fpsStart = now(); fpsFrames = 0; cost = 0; frames = 0; } });
            add(4, "", new Act() { public void run() { double[] s = sum.get(w); if (s == null) sum.put(w, s = new double[4]); double d = now() - fpsStart; s[0] += fpsFrames; s[1] += d; s[2] += cost; s[3] += frames; log(String.format("  %s: %.0f FPS", w, fpsFrames / d)); } });
        }
        add(.1, "", new Act() { public void run() { double base = sum.get("butterfly")[0] / sum.get("butterfly")[1];
            for (java.util.Map.Entry<String, double[]> e : sum.entrySet()) { double[] s = e.getValue(); log(String.format("FPS %-20s %5.0f  (%.3f ms por quadro, %+.1f%% da butterfly, CPU da faca %.3f ms)", e.getKey(), s[0] / s[1], 1000 * s[1] / s[0], 100 * (s[0] / s[1] / base - 1), 1000 * s[2] / Math.max(1, s[3]))); } } });
    }
    @SubscribeEvent public void tick(TickEvent.ClientTickEvent e) {
        if (e.phase != TickEvent.Phase.START) return;
        if (!started) {
            if (mc.currentScreen instanceof GuiMainMenu) {
                started = true; mc.gameSettings.pauseOnLostFocus = false; mc.gameSettings.enableVsync = false; org.lwjgl.opengl.Display.setVSyncEnabled(false); mc.gameSettings.limitFramerate = 260; mc.gameSettings.guiScale = 2;
                WorldSettings w = new WorldSettings(1L, WorldSettings.GameType.SURVIVAL, false, false, WorldType.FLAT); w.enableCommands();
                mc.launchIntegratedServer("bkteste", "bkteste", w); due = now() + 4;
            }
        }
    }

    @SubscribeEvent public void frame(TickEvent.RenderTickEvent e) {
        if (e.phase != TickEvent.Phase.END || !started || mc.thePlayer == null || mc.theWorld == null) return;
        fpsFrames++;
        if (at == 0 && due == 0) due = now();
        if (at < steps.size() && now() >= due + steps.get(at).wait) {
            Step s = steps.get(at++); if (!s.name.isEmpty()) log("- " + s.name);
            try { s.act.run(); } catch (Throwable t) { fail++; log("FALHA excecao em " + s.name); t.printStackTrace(); }
            due = now();
        }
    }

    /** BK_LUNAR=1: modelo comum por cima do nosso, como o Lunar, que nao chama handlePerspective. */
    @SubscribeEvent(priority = EventPriority.LOWEST) public void bake(net.minecraftforge.client.event.ModelBakeEvent e) {
        String mode = System.getenv("BK_LUNAR"); if (mode == null) return; final boolean raw = mode.equals("2");
        for (String s : new String[] {"wooden", "stone", "iron", "golden", "diamond"}) {
            net.minecraft.client.resources.model.ModelResourceLocation l = new net.minecraft.client.resources.model.ModelResourceLocation("minecraft:" + s + "_sword", "inventory");
            net.minecraft.client.resources.model.IBakedModel w = e.modelRegistry.getObject(l);
            if (raw) w = net.minecraftforge.fml.relauncher.ReflectionHelper.<net.minecraft.client.resources.model.IBakedModel, Object>getPrivateValue((Class<Object>) (Class<?>) w.getClass(), w, "base");
            final net.minecraft.client.resources.model.IBakedModel m = w;
            e.modelRegistry.putObject(l, (net.minecraft.client.resources.model.IBakedModel) java.lang.reflect.Proxy.newProxyInstance(AutoTest.class.getClassLoader(), new Class[] {net.minecraft.client.resources.model.IBakedModel.class}, new java.lang.reflect.InvocationHandler() {
                public Object invoke(Object p, java.lang.reflect.Method k, Object[] a) throws Throwable { return k.invoke(m, a); }
            }));
        }
        log("imitando o Lunar");
    }

    // compara o estado do OpenGL antes e depois do desenho da faca
    @SubscribeEvent(priority = EventPriority.HIGHEST) public void pre(RenderWorldLastEvent e) { before = snapshot(); t0 = System.nanoTime(); }
    @SubscribeEvent(priority = EventPriority.LOWEST) public void post(RenderWorldLastEvent e) {
        cost += (System.nanoTime() - t0) / 1e9; frames++;
        Object[] a = snapshot();
        for (int i = 0; i < a.length; i++) if (!a[i].equals(before[i])) { if (diffs++ < 8) log("GL diferente [" + i + "] " + before[i] + " -> " + a[i]); }
    }

    private static final int[] CAPS = {GL11.GL_BLEND, GL11.GL_DEPTH_TEST, GL11.GL_ALPHA_TEST, GL11.GL_CULL_FACE, GL11.GL_LIGHTING, GL11.GL_FOG, GL11.GL_SCISSOR_TEST, GL11.GL_STENCIL_TEST, GL13.GL_MULTISAMPLE, GL11.GL_NORMALIZE, GL12_RESCALE()};
    private static int GL12_RESCALE() { return 0x803A; }
    private static final int[] INTS = {GL20.GL_CURRENT_PROGRAM, GL30.GL_DRAW_FRAMEBUFFER_BINDING, GL30.GL_READ_FRAMEBUFFER_BINDING, GL30.GL_VERTEX_ARRAY_BINDING, GL15.GL_ARRAY_BUFFER_BINDING, GL13.GL_ACTIVE_TEXTURE, GL13.GL_CLIENT_ACTIVE_TEXTURE,
        GL11.GL_DEPTH_FUNC, GL11.GL_BLEND_SRC, GL11.GL_BLEND_DST, GL11.GL_ALPHA_TEST_FUNC, GL11.GL_CULL_FACE_MODE, GL11.GL_MATRIX_MODE, GL11.GL_DRAW_BUFFER, GL11.GL_ATTRIB_STACK_DEPTH, GL11.GL_CLIENT_ATTRIB_STACK_DEPTH, GL11.GL_MODELVIEW_STACK_DEPTH, GL11.GL_PROJECTION_STACK_DEPTH, GL11.GL_UNPACK_ALIGNMENT, GL30.GL_RENDERBUFFER_BINDING, GL11.GL_SHADE_MODEL};
    private static final IntBuffer IB = BufferUtils.createIntBuffer(16); private static final FloatBuffer FB = BufferUtils.createFloatBuffer(16); private static final ByteBuffer BB = BufferUtils.createByteBuffer(16);

    private static Object[] snapshot() {
        List<Object> r = new ArrayList<Object>();
        for (int c : CAPS) r.add(GL11.glIsEnabled(c));
        for (int c : INTS) { IB.clear(); GL11.glGetInteger(c, IB); r.add(IB.get(0)); }
        IB.clear(); GL11.glGetInteger(GL11.GL_VIEWPORT, IB); r.add(IB.get(0) + "," + IB.get(1) + "," + IB.get(2) + "," + IB.get(3));
        for (int m : new int[] {GL11.GL_MODELVIEW_MATRIX, GL11.GL_PROJECTION_MATRIX, GL11.GL_TEXTURE_MATRIX, GL11.GL_CURRENT_COLOR, GL11.GL_COLOR_CLEAR_VALUE}) { FB.clear(); GL11.glGetFloat(m, FB); float[] f = new float[16]; FB.get(f); r.add(Arrays.toString(f)); }
        BB.clear(); GL11.glGetBoolean(GL11.GL_COLOR_WRITEMASK, BB); r.add(BB.get(0) + "," + BB.get(1) + "," + BB.get(2) + "," + BB.get(3)); r.add(GL11.glGetBoolean(GL11.GL_DEPTH_WRITEMASK));
        int act = GL11.glGetInteger(GL13.GL_ACTIVE_TEXTURE);
        for (int u = 0; u < 5; u++) { GL13.glActiveTexture(GL13.GL_TEXTURE0 + u); r.add(GL11.glGetInteger(GL11.GL_TEXTURE_BINDING_2D)); r.add(GL11.glIsEnabled(GL11.GL_TEXTURE_2D)); }
        GL13.glActiveTexture(act);
        for (int i = 0; i < 3; i++) { IB.clear(); GL20.glGetVertexAttrib(i, GL20.GL_VERTEX_ATTRIB_ARRAY_ENABLED, IB); r.add(IB.get(0)); }
        return r.toArray();
    }
}

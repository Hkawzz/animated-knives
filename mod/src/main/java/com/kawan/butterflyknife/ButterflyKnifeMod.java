package com.kawan.butterflyknife;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.resources.model.IBakedModel;
import net.minecraft.client.resources.model.ModelResourceLocation;
import net.minecraft.client.settings.KeyBinding;
import net.minecraft.item.Item;
import net.minecraft.item.ItemSword;
import net.minecraftforge.client.event.ModelBakeEvent;
import net.minecraftforge.client.event.RenderHandEvent;
import net.minecraftforge.client.event.RenderWorldLastEvent;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.client.registry.ClientRegistry;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.common.Mod.EventHandler;
import net.minecraftforge.fml.common.event.FMLInitializationEvent;
import net.minecraftforge.fml.common.event.FMLPreInitializationEvent;
import net.minecraftforge.fml.common.eventhandler.EventPriority;
import net.minecraftforge.fml.common.eventhandler.SubscribeEvent;
import net.minecraftforge.fml.common.gameevent.InputEvent;
import net.minecraftforge.fml.common.gameevent.TickEvent;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.lwjgl.input.Keyboard;
import org.lwjgl.input.Mouse;

/** Mod somente visual: nao envia pacotes nem altera alcance, hitbox ou velocidade de ataque. */
@Mod(modid = ButterflyKnifeMod.MODID, name = "Butterfly Knife", version = "2.1", clientSideOnly = true, acceptedMinecraftVersions = "[1.8.9]")
public class ButterflyKnifeMod {
    public static final String MODID = "butterflyknife";
    public static final Logger LOG = LogManager.getLogger("ButterflyKnife");
    public static KnifeView view;

    private static final String CATEGORY = "key.categories.butterflyknife";
    // G em vez de B para a skin: B ja abre a Emote Wheel do Lunar.
    private final KeyBinding inspect = new KeyBinding("key.butterflyknife.inspect", Keyboard.KEY_F, CATEGORY);
    private final KeyBinding knife = new KeyBinding("key.butterflyknife.knife", Keyboard.KEY_V, CATEGORY);
    private final KeyBinding skin = new KeyBinding("key.butterflyknife.skin", Keyboard.KEY_G, CATEGORY);
    // U e virgula nao sao usadas pelo jogo, pelo Lunar, pelo OptiFine nem pelo ReplayMod.
    private final KeyBinding glove = new KeyBinding("key.butterflyknife.glove", Keyboard.KEY_U, CATEGORY);
    private final KeyBinding gloveColor = new KeyBinding("key.butterflyknife.gloveColor", Keyboard.KEY_COMMA, CATEGORY);
    private final KeyBinding reload = new KeyBinding("key.butterflyknife.reload", Keyboard.KEY_NONE, CATEGORY);

    @EventHandler
    public void preInit(FMLPreInitializationEvent e) {
        view = new KnifeView(new Settings(new java.io.File(e.getModConfigurationDirectory(), "butterflyknife.properties")));
        MinecraftForge.EVENT_BUS.register(this); MinecraftForge.EVENT_BUS.register(new HeldKnife(view));
    }

    @EventHandler
    public void init(FMLInitializationEvent e) {
        for (KeyBinding k : new KeyBinding[] {inspect, knife, skin, glove, gloveColor, reload}) ClientRegistry.registerKeyBinding(k);
    }

    /** Em primeira pessoa o modelo da espada fica vazio; em todo o resto (icone, chao, terceira pessoa) e o original. */
    @SubscribeEvent
    public void onModelBake(ModelBakeEvent e) {
        List<String> done = new ArrayList<String>(); SwordModel.reset();
        for (Object o : Item.itemRegistry) {
            if (!(o instanceof ItemSword)) continue;
            Object id = Item.itemRegistry.getNameForObject((Item) o);
            ModelResourceLocation loc = new ModelResourceLocation(String.valueOf(id), "inventory");
            IBakedModel m = e.modelRegistry.getObject(loc);
            if (m != null && !(m instanceof SwordModel)) { e.modelRegistry.putObject(loc, new SwordModel(m)); done.add(String.valueOf(id)); }
        }
        LOG.info("Espadas com faca em primeira pessoa: {}", done);
        view.reload();                  // o jogo dispara este evento a cada recarga de recursos (F3+T)
    }

    // Leitura direta do evento: funciona mesmo que outro mod use a mesma tecla.
    @SubscribeEvent
    public void onKey(InputEvent.KeyInputEvent e) {
        if (Keyboard.getEventKeyState() && !Keyboard.isRepeatEvent()) press(Keyboard.getEventKey() == 0 ? Keyboard.getEventCharacter() + 256 : Keyboard.getEventKey());
    }

    @SubscribeEvent
    public void onMouse(InputEvent.MouseInputEvent e) {
        if (Mouse.getEventButtonState()) press(Mouse.getEventButton() - 100);
    }

    void press(int code) {
        if (code == 0) return;
        if (code == inspect.getKeyCode()) view.inspect();
        else if (code == knife.getKeyCode()) view.nextKnife();
        else if (code == skin.getKeyCode()) view.nextSkin();
        else if (code == glove.getKeyCode()) view.nextGlove();
        else if (code == gloveColor.getKeyCode()) view.nextGloveColor();
        else if (code == reload.getKeyCode()) view.reload();
    }

    @SubscribeEvent
    public void onTick(TickEvent.ClientTickEvent e) { if (e.phase == TickEvent.Phase.END) view.tick(); }

    @SubscribeEvent
    public void onRender(RenderWorldLastEvent e) { view.render(e.partialTicks); }

    /** Com a faca na tela, a mao comum nao e desenhada. Nao depende do modelo da espada, que o Lunar trata do jeito dele. */
    @SubscribeEvent(priority = EventPriority.LOWEST)
    public void onHand(RenderHandEvent e) { if (view.replacesHand()) { e.setCanceled(true); view.overlays(e.partialTicks); } }
}
package com.kawan.butterflyknife;

import java.util.Collections;
import java.util.List;
import java.util.Set;
import java.util.WeakHashMap;
import net.minecraft.client.Minecraft;
import net.minecraft.client.entity.AbstractClientPlayer;
import net.minecraft.client.model.ModelBiped;
import net.minecraft.client.renderer.GlStateManager;
import net.minecraft.client.renderer.entity.RenderPlayer;
import net.minecraft.client.renderer.entity.RendererLivingEntity;
import net.minecraft.client.renderer.entity.layers.LayerHeldItem;
import net.minecraft.client.renderer.entity.layers.LayerRenderer;
import net.minecraft.entity.EntityLivingBase;
import net.minecraftforge.client.event.RenderPlayerEvent;
import net.minecraftforge.fml.common.eventhandler.EventPriority;
import net.minecraftforge.fml.common.eventhandler.SubscribeEvent;

/** Faca na mao do proprio jogador em terceira pessoa e no boneco do inventario. Os outros jogadores nao mudam. */
public final class HeldKnife {
    private final KnifeView view; private final Set<RenderPlayer> done = Collections.newSetFromMap(new WeakHashMap<RenderPlayer, Boolean>());
    private boolean active;

    HeldKnife(KnifeView view) { this.view = view; }

    // LOWEST: se outro mod cancelar o desenho do jogador, este metodo nem e chamado
    @SubscribeEvent(priority = EventPriority.LOWEST)
    public void pre(RenderPlayerEvent.Pre e) {
        active = e.entityPlayer == Minecraft.getMinecraft().thePlayer && view.showsHeld();
        if (active && done.add(e.renderer)) { skipSword(e.renderer); e.renderer.addLayer(new Layer(e.renderer)); }
        SwordModel.hide(SwordModel.firstHidden(), active);
    }

    @SubscribeEvent
    public void post(RenderPlayerEvent.Post e) { active = false; SwordModel.hide(SwordModel.firstHidden(), false); }

    /** A camada que desenha o item na mao passa a pular a espada enquanto a faca estiver no lugar. */
    @SuppressWarnings({"unchecked", "rawtypes"})
    private void skipSword(final RenderPlayer r) {
        try {
            List list = net.minecraftforge.fml.relauncher.ReflectionHelper.getPrivateValue(RendererLivingEntity.class, r, "layerRenderers", "field_177097_h"); int n = 0;
            for (int i = 0; i < list.size(); i++) {
                if (!(list.get(i) instanceof LayerHeldItem)) continue;
                final LayerRenderer old = (LayerRenderer) list.get(i); n++;
                list.set(i, new LayerHeldItem(r) {
                    @Override public void doRenderLayer(EntityLivingBase p, float a, float b, float c, float d, float e, float f, float g) {
                        if (!active || p != Minecraft.getMinecraft().thePlayer) old.doRenderLayer(p, a, b, c, d, e, f, g);
                    }
                    @Override public boolean shouldCombineTextures() { return old.shouldCombineTextures(); }
                });
            }
            ButterflyKnifeMod.LOG.info("Terceira pessoa: {} camada(s) de item ajustada(s)", n);
        } catch (Exception e) { ButterflyKnifeMod.LOG.warn("Camada do item nao encontrada; a espada pode aparecer em terceira pessoa", e); }
    }

    private final class Layer implements LayerRenderer<AbstractClientPlayer> {
        private final RenderPlayer renderer;
        Layer(RenderPlayer r) { renderer = r; }

        public void doRenderLayer(AbstractClientPlayer p, float limb, float amount, float pt, float age, float yaw, float pitch, float scale) {
            if (!active || p != Minecraft.getMinecraft().thePlayer) return;
            GlStateManager.pushMatrix();
            if (p.isSneaking()) GlStateManager.translate(0, .2f, 0);
            ((ModelBiped) renderer.getMainModel()).postRenderArm(.0625f);
            view.renderHeld(p, pt);
            GlStateManager.popMatrix();
        }

        public boolean shouldCombineTextures() { return false; }
    }
}

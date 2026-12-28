package com.kawan.butterflyknife;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import javax.vecmath.Matrix4f;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.renderer.block.model.ItemCameraTransforms;
import net.minecraft.client.renderer.block.model.ItemCameraTransforms.TransformType;
import net.minecraft.client.renderer.block.model.ItemTransformVec3f;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.renderer.vertex.DefaultVertexFormats;
import net.minecraft.client.renderer.vertex.VertexFormat;
import net.minecraft.client.resources.model.IBakedModel;
import net.minecraft.util.EnumFacing;
import net.minecraftforge.client.model.IFlexibleBakedModel;
import net.minecraftforge.client.model.IPerspectiveAwareModel;
import org.apache.commons.lang3.tuple.Pair;
import org.lwjgl.util.vector.Vector3f;

/**
 * Repassa tudo ao modelo original da espada, menos onde a faca aparece no lugar dela.
 * Esconde por dois caminhos: modelo vazio (Forge comum) e escala zero nas transformacoes,
 * porque o Lunar nao chama handlePerspective e le as transformacoes direto.
 */
final class SwordModel implements IPerspectiveAwareModel {
    private static final List<SwordModel> ALL = new ArrayList<SwordModel>();
    private static boolean first, third;

    private final IBakedModel base; private final SwordModel hidden;
    private final ItemCameraTransforms tf; private final Vector3f firstScale, thirdScale;

    SwordModel(IBakedModel base) { this(base, new SwordModel(base, null)); ALL.add(this); apply(); }

    private SwordModel(IBakedModel base, SwordModel hidden) {
        this.base = base; this.hidden = hidden;
        ItemCameraTransforms b = base.getItemCameraTransforms();
        ItemTransformVec3f t = copy(b.getTransform(TransformType.THIRD_PERSON)), f = copy(b.getTransform(TransformType.FIRST_PERSON));
        thirdScale = new Vector3f(t.scale); firstScale = new Vector3f(f.scale);
        tf = new ItemCameraTransforms(t, f, b.getTransform(TransformType.HEAD), b.getTransform(TransformType.GUI), b.getTransform(TransformType.GROUND), b.getTransform(TransformType.FIXED));
    }

    private static ItemTransformVec3f copy(ItemTransformVec3f t) { return new ItemTransformVec3f(new Vector3f(t.rotation), new Vector3f(t.translation), new Vector3f(t.scale)); }

    static void reset() { ALL.clear(); }

    /** Diz onde a espada esta escondida agora. Altera as escalas no lugar, para valer mesmo se alguem guardou o objeto. */
    static void hide(boolean firstPerson, boolean thirdPerson) {
        if (first == firstPerson && third == thirdPerson) return;
        first = firstPerson; third = thirdPerson;
        for (SwordModel m : ALL) m.apply();
    }

    private void apply() {
        if (first) tf.getTransform(TransformType.FIRST_PERSON).scale.set(0, 0, 0); else tf.getTransform(TransformType.FIRST_PERSON).scale.set(firstScale);
        if (third) tf.getTransform(TransformType.THIRD_PERSON).scale.set(0, 0, 0); else tf.getTransform(TransformType.THIRD_PERSON).scale.set(thirdScale);
    }

    static boolean firstHidden() { return first; }
    static boolean thirdHidden() { return third; }

    public Pair<? extends IFlexibleBakedModel, Matrix4f> handlePerspective(TransformType t) {
        if (hidden != null && (t == TransformType.FIRST_PERSON && first || t == TransformType.THIRD_PERSON && third)) return Pair.of(hidden, null);
        if (base instanceof IPerspectiveAwareModel) return ((IPerspectiveAwareModel) base).handlePerspective(t);
        tf.applyTransform(t);                                  // mesmo caminho do jogo para modelos comuns
        return Pair.of(this, null);
    }

    public List<BakedQuad> getFaceQuads(EnumFacing f) { return hidden == null ? Collections.<BakedQuad>emptyList() : base.getFaceQuads(f); }
    public List<BakedQuad> getGeneralQuads() { return hidden == null ? Collections.<BakedQuad>emptyList() : base.getGeneralQuads(); }
    public boolean isAmbientOcclusion() { return base.isAmbientOcclusion(); }
    public boolean isGui3d() { return base.isGui3d(); }
    public boolean isBuiltInRenderer() { return base.isBuiltInRenderer(); }
    public TextureAtlasSprite getParticleTexture() { return base.getParticleTexture(); }
    public ItemCameraTransforms getItemCameraTransforms() { return tf; }
    public VertexFormat getFormat() { return base instanceof IFlexibleBakedModel ? ((IFlexibleBakedModel) base).getFormat() : DefaultVertexFormats.ITEM; }
}

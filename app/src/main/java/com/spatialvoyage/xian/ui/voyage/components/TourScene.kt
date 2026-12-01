package com.spatialvoyage.xian.ui.voyage.components

import android.util.Log
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.sizeIn
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.pico.spatial.core.ecs.DirectionalLightComponent
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.EulerAngles
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.ui.foundation.content.SpatialView
import com.spatialvoyage.xian.domain.model.ScenePose
import com.spatialvoyage.xian.domain.model.Site
import com.spatialvoyage.xian.domain.model.Viewpoint
import kotlinx.coroutines.CancellationException

private const val TAG = "CityTraces"
private const val PANEL = "visit-guide"
private const val MARKER = "scene-discovery"
private const val EYE_HEIGHT = 1.60f

@Composable
internal fun TourScene(
    site: Site, viewpoint: Viewpoint, markerText: String?, onInspect: () -> Unit,
    onLoaded: () -> Unit, onLoadFailed: () -> Unit,
    guide: @Composable () -> Unit,
) {
    val current by rememberUpdatedState(viewpoint)
    val markerLabel by rememberUpdatedState(markerText)
    val inspect by rememberUpdatedState(onInspect)
    val loaded by rememberUpdatedState(onLoaded)
    val failed by rememberUpdatedState(onLoadFailed)
    val model = remember { TourEntities() }
    DisposableEffect(model) {
        onDispose { model.close() }
    }

    SpatialView(
        modifier = Modifier.fillMaxSize(),
        attachments = {
            AttachmentPanel(PANEL) { guide() }
            AttachmentPanel(MARKER) {
                markerLabel?.let { label ->
                    TourButton(label, selected = true, modifier = Modifier.sizeIn(minWidth = 110.dp, minHeight = 52.dp)) {
                        inspect()
                    }
                }
            }
        },
        initial = { content, attachments ->
            attachments.entity(PANEL)?.let { panel ->
                panel.transform().setPosition(Vector3(-.31f, .96f, -1.40f))
                content.addEntity(panel)
            }
            val marker = attachments.entity(MARKER)?.also { panel ->
                panel.transform().setPosition(Vector3(0f, -100f, -1f))
                content.addEntity(panel)
            }
            try {
                val scene = Entity.loadSuspend("asset://" + site.modelPath)
                model.attach(scene)
                place(scene, marker, current)
                content.addEntity(scene)
                if (!site.photogrammetry) {
                    model.light(Color4(1f, .987f, .954f, 1f), 2450f, EulerAngles(-52f, -27f, 0f)).let(content::addEntity)
                    model.light(Color4(.86f, .92f, 1f, 1f), 1050f, EulerAngles(-35f, 128f, 0f)).let(content::addEntity)
                }
                Log.i(TAG, "Stage ready site=${site.id} viewpoint=${current.id}")
                loaded()
            } catch (error: CancellationException) {
                throw error
            } catch (error: Exception) {
                Log.e(TAG, "Could not load ${site.id}", error)
                failed()
            }
        },
        update = { _, attachments ->
            val view = current
            val root = model.root
            if (root != null && model.lastView != view.id) {
                place(root, attachments.entity(MARKER), view)
                model.lastView = view.id
                Log.i(TAG, "Viewpoint=${view.id}")
            }
        },
    )
}

private fun place(root: Entity, marker: Entity?, view: Viewpoint) {
    val pose = ScenePose.align(view, EYE_HEIGHT)
    val (x,y,z) = pose.translation
    root.transform().apply {
        setPosition(Vector3(x,y,z))
        setEulerAngles(EulerAngles(0f, pose.yawDegrees, 0f))
    }
    val anchor = view.discovery?.let { pose.placeMarker(it.anchor, EYE_HEIGHT) }
    marker?.transform()?.setPosition(anchor?.let { Vector3(it.x, it.y, it.z) } ?: Vector3(0f, -100f, -1f))
}

private fun Entity.transform(): TransformComponent =
    components.get<TransformComponent>() ?: TransformComponent().also { components.set(it) }

private class TourEntities {
    private val owned = mutableListOf<Entity>()
    private var disposed = false
    var root: Entity? = null
        private set
    var lastView: String? = null

    fun attach(entity: Entity) {
        own(entity)
        root = entity
        lastView = null
    }

    fun light(color: Color4, intensity: Float, angles: EulerAngles): Entity {
        val entity = Entity()
        own(entity)
        entity.transform().setEulerAngles(angles)
        entity.components.set(DirectionalLightComponent(color, intensity))
        return entity
    }

    private fun own(entity: Entity) {
        if (disposed) {
            if (entity.valid) entity.destroy()
            throw CancellationException("The visit has already closed")
        }
        owned += entity
    }

    fun close() {
        disposed = true
        root = null
        owned.asReversed().forEach { if (it.valid) it.destroy() }
        owned.clear()
    }
}

package com.spatialvoyage.xian.domain.model

import kotlin.math.cos
import kotlin.math.sin
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ScenePoseTest {
    @Test
    fun initialVantagePreservesHorizonAndPlacesEyeAtNominalHeight() {
        val view = Viewpoint("overview", "overview", Position(0f, 4.63f, 8.8f),
            Position(0f, 0.16f, -14.7f), "")
        val pose = ScenePose.align(view, 1.6f)
        assertEquals(0f, pose.yawDegrees, 0.001f)
        assertEquals(1.6f, pose.translation.y + view.eye.y, 0.001f)
        assertEquals(0f, pose.translation.z + view.eye.z, 0.001f)
    }

    @Test
    fun offsetVantagePutsEyeAtOriginAndTargetAtCenterOfView() {
        val view = Viewpoint("detail", "detail", Position(2.55f, 1.62f, -.15f),
            Position(1.08f, 1.36f, -5.3f), "")
        val pose = ScenePose.align(view, 1.6f)
        val turn = Math.toRadians(pose.yawDegrees.toDouble())
        fun x(point: Position) = cos(turn) * point.x + sin(turn) * point.z + pose.translation.x
        fun z(point: Position) = -sin(turn) * point.x + cos(turn) * point.z + pose.translation.z
        assertEquals(0.0, x(view.eye), 0.0001)
        assertEquals(0.0, z(view.eye), 0.0001)
        assertEquals(0.0, x(view.look), 0.0001)
        assertTrue(z(view.look) < 0)
    }

    @Test
    fun markerChangesDepthWithoutChangingSightline() {
        val view = Viewpoint("wall", "wall", Position(0f, 1.6f, 0f), Position(8f, 1.6f, 0f), "")
        val marker = requireNotNull(ScenePose.align(view, 1.6f).placeMarker(Position(8f, 2.6f, 2f), 1.6f))
        assertEquals(-1.95f, marker.z, 0.0001f)
        assertEquals(2f / 8f, marker.x / -marker.z, 0.0001f)
        assertEquals(1f / 8f, (marker.y - 1.6f) / -marker.z, 0.0001f)
    }

    @Test
    fun markerBehindTheStandIsHidden() {
        val pose = ScenePose(Position(0f, 0f, 0f), 0f)
        assertNull(pose.placeMarker(Position(1f, 1.6f, .5f), 1.6f))
    }
}

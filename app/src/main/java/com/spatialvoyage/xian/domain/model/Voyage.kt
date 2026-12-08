package com.spatialvoyage.xian.domain.model

import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.sin

data class Position(val x: Float, val y: Float, val z: Float)

data class Discovery(
    val title: String, val anchor: Position, val question: String,
    val choices: List<String>, val answer: Int, val explanation: String,
)

data class Viewpoint(
    val id: String, val name: String, val eye: Position, val look: Position, val note: String,
    val discovery: Discovery? = null,
    val caption: String? = null,
)

data class Site(
    val id: String, val district: String, val name: String, val shortName: String,
    val lead: String, val caption: String, val enterLabel: String,
    val modelPath: String, val coverPath: String, val views: List<Viewpoint>,
    val photogrammetry: Boolean = false,
    val brief: String = "",
) {
    val observationCount = views.count { it.discovery != null }

    fun isComplete(observed: Set<String>): Boolean =
        views.all { it.discovery == null || it.id in observed }
}

data class City(val id: String, val name: String, val sites: List<Site>)
data class VoyageCatalog(val cities: List<City>, val labels: Map<String, String>) {
    fun label(key: String) = labels.getValue(key)

    fun progress(site: Site, observed: Set<String>) = label("progress")
        .replace("{seen}", site.views.count { it.discovery != null && it.id in observed }.toString())
        .replace("{total}", site.observationCount.toString())

    /** City-wide aggregate over discovery viewpoints only; derived per current city, no cross-city mix. */
    fun cityProgress(city: City, observed: (siteId: String) -> Set<String>): Pair<Int, Int> {
        val total = city.sites.sumOf { it.observationCount }
        val seen = city.sites.sumOf { site ->
            site.views.count { it.discovery != null && it.id in observed(site.id) }
        }
        return seen to total
    }
}

data class ScenePose(val translation: Position, val yawDegrees: Float) {
    fun placeMarker(anchor: Position, eyeHeight: Float): Position? {
        val radians = Math.toRadians(yawDegrees.toDouble())
        val cosine = cos(radians).toFloat()
        val sine = sin(radians).toFloat()
        val x = cosine * anchor.x + sine * anchor.z + translation.x
        val y = anchor.y + translation.y
        val depth = sine * anchor.x - cosine * anchor.z - translation.z
        if (depth <= .30f) return null
        // Move the label forward along the same sightline so nearby geometry can't cover it.
        val markerDepth = (depth * .80f).coerceAtMost(1.95f)
        val ratio = markerDepth / depth
        return Position(x * ratio, eyeHeight + (y - eyeHeight) * ratio, -markerDepth)
    }

    companion object {
        fun align(view: Viewpoint, eyeHeight: Float): ScenePose {
            val yaw = atan2(view.look.x - view.eye.x, view.eye.z - view.look.z)
            val cosine = cos(yaw)
            val sine = sin(yaw)
            return ScenePose(
                Position(
                    -cosine * view.eye.x - sine * view.eye.z,
                    eyeHeight - view.eye.y,
                    sine * view.eye.x - cosine * view.eye.z,
                ),
                Math.toDegrees(yaw.toDouble()).toFloat(),
            )
        }
    }
}

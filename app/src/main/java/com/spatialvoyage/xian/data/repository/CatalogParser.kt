package com.spatialvoyage.xian.data.repository

import com.spatialvoyage.xian.domain.model.City
import com.spatialvoyage.xian.domain.model.Discovery
import com.spatialvoyage.xian.domain.model.Position
import com.spatialvoyage.xian.domain.model.Site
import com.spatialvoyage.xian.domain.model.Viewpoint
import com.spatialvoyage.xian.domain.model.VoyageCatalog

/**
 * Pure catalog modeling/validation. Takes primitive Map/List structures only, so it can be
 * exercised from plain JVM unit tests without org.json or Android classes.
 */
internal object CatalogParser {

    fun parse(root: Map<String, Any?>): VoyageCatalog {
        val cities = list(root["cities"]).map(::city)
        val copy = obj(root["copy"])
        val labels = copy.entries.associate { (key, value) -> key to value as String }
        return VoyageCatalog(cities, labels)
    }

    private fun city(raw: Any?): City {
        val m = obj(raw)
        return City(str(m, "id"), str(m, "name"), list(m["sites"]).map(::site))
    }

    private fun site(raw: Any?): Site {
        val m = obj(raw)
        val views = list(m["views"]).map(::viewpoint).also { require(it.isNotEmpty()) }
        return Site(
            id = str(m, "id"),
            district = str(m, "district"),
            name = str(m, "name"),
            shortName = (m["shortName"] as? String) ?: str(m, "name"),
            lead = str(m, "lead"),
            caption = str(m, "caption"),
            enterLabel = str(m, "enterLabel"),
            modelPath = str(m, "asset"),
            coverPath = str(m, "cover"),
            photogrammetry = (m["photogrammetry"] as? Boolean) ?: false,
            brief = (m["brief"] as? String) ?: "",
            views = views,
        )
    }

    private fun viewpoint(raw: Any?): Viewpoint {
        val m = obj(raw)
        return Viewpoint(
            id = str(m, "id"),
            name = str(m, "name"),
            eye = position(m["eye"]),
            look = position(m["look"]),
            note = str(m, "note"),
            discovery = (m["discovery"] as? Map<*, *>)?.let { discovery(it) },
            caption = (m["caption"] as? String)?.takeIf { it.isNotBlank() },
        )
    }

    private fun discovery(raw: Any?): Discovery {
        val m = obj(raw)
        val choices = list(m["choices"]).map { it as String }
        val answer = (m["answer"] as Number).toInt()
        require(choices.size in 2..3 && answer in choices.indices)
        return Discovery(
            title = str(m, "title"),
            anchor = position(m["anchor"]),
            question = str(m, "question"),
            choices = choices,
            answer = answer,
            explanation = str(m, "explanation"),
        )
    }

    private fun position(raw: Any?): Position {
        val values = list(raw)
        require(values.size == 3)
        return Position(
            (values[0] as Number).toFloat(),
            (values[1] as Number).toFloat(),
            (values[2] as Number).toFloat(),
        )
    }

    @Suppress("UNCHECKED_CAST")
    private fun obj(value: Any?): Map<String, Any?> = value as Map<String, Any?>
    @Suppress("UNCHECKED_CAST")
    private fun list(value: Any?): List<Any?> = value as List<Any?>
    private fun str(map: Map<String, Any?>, key: String): String = map[key] as String
}

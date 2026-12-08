package com.spatialvoyage.xian.data.repository

import android.content.res.AssetManager
import com.spatialvoyage.xian.domain.model.VoyageCatalog
import org.json.JSONArray
import org.json.JSONObject

interface VoyageRepository {
    fun load(): VoyageCatalog
}

class AssetVoyageRepository(private val assets: AssetManager) : VoyageRepository {
    override fun load(): VoyageCatalog {
        val document = assets.open("catalog.json").bufferedReader().use { JSONObject(it.readText()) }
        @Suppress("UNCHECKED_CAST")
        return CatalogParser.parse(convert(document) as Map<String, Any?>)
    }

    private fun convert(value: Any?): Any? = when (value) {
        is JSONObject -> value.keys().asSequence().associate { it to convert(value.get(it)) }
        is JSONArray -> List(value.length()) { convert(value.get(it)) }
        JSONObject.NULL -> null
        else -> value
    }
}

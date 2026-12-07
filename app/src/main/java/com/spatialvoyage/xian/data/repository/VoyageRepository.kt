package com.spatialvoyage.xian.data.repository

import android.content.res.AssetManager
import com.spatialvoyage.xian.domain.model.City
import com.spatialvoyage.xian.domain.model.Discovery
import com.spatialvoyage.xian.domain.model.Position
import com.spatialvoyage.xian.domain.model.Site
import com.spatialvoyage.xian.domain.model.Viewpoint
import com.spatialvoyage.xian.domain.model.VoyageCatalog
import org.json.JSONArray
import org.json.JSONObject

interface VoyageRepository {
    fun load(): VoyageCatalog
}

class AssetVoyageRepository(private val assets: AssetManager) : VoyageRepository {
    override fun load(): VoyageCatalog {
        val document = assets.open("catalog.json").bufferedReader().use { JSONObject(it.readText()) }
        val copy = document.getJSONObject("copy")
        return VoyageCatalog(
            cities = document.getJSONArray("cities").mapObjects { city ->
                City(city.getString("id"), city.getString("name"), city.getJSONArray("sites").mapObjects(::site))
            },
            labels = copy.keys().asSequence().associateWith(copy::getString),
        )
    }

    private fun site(json: JSONObject) = Site(
        id = json.getString("id"),
        district = json.getString("district"),
        name = json.getString("name"),
        shortName = json.optString("shortName", json.getString("name")),
        lead = json.getString("lead"),
        caption = json.getString("caption"),
        enterLabel = json.getString("enterLabel"),
        modelPath = json.getString("asset"),
        coverPath = json.getString("cover"),
        photogrammetry = json.optBoolean("photogrammetry"),
        brief = json.optString("brief"),
        views = json.getJSONArray("views").mapObjects { view ->
            Viewpoint(view.getString("id"), view.getString("name"), view.position("eye"),
                view.position("look"), view.getString("note"), view.optJSONObject("discovery")?.let(::discovery),
                view.optString("caption").takeIf { it.isNotBlank() })
        }.also { require(it.isNotEmpty()) },
    )

    private fun discovery(json: JSONObject): Discovery {
        val choices = json.getJSONArray("choices").let { items -> List(items.length(), items::getString) }
        val answer = json.getInt("answer")
        require(choices.size in 2..3 && answer in choices.indices)
        return Discovery(json.getString("title"), json.position("anchor"), json.getString("question"),
            choices, answer, json.getString("explanation"))
    }

    private fun JSONObject.position(key: String): Position = getJSONArray(key).let { values ->
        Position(values.getDouble(0).toFloat(), values.getDouble(1).toFloat(), values.getDouble(2).toFloat())
    }

    private fun <T> JSONArray.mapObjects(convert: (JSONObject) -> T): List<T> =
        List(length()) { convert(getJSONObject(it)) }
}

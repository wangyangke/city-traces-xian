package com.spatialvoyage.xian.data.repository

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.Assert.assertThrows

class CatalogParserTest {

    private fun discovery(id: String, answer: Int = 0) = mapOf<String, Any?>(
        "title" to "看点$id",
        "anchor" to listOf(1.0, 1.6, -2.0),
        "question" to "问题$id",
        "choices" to listOf("甲", "乙"),
        "answer" to answer,
        "explanation" to "解释$id",
    )

    private fun view(id: String, discovery: Map<String, Any?>? = null, caption: String? = null) = mapOf<String, Any?>(
        "id" to id,
        "name" to "站位$id",
        "eye" to listOf(0.0, 1.6, 4.0),
        "look" to listOf(0.0, 1.0, -5.0),
        "note" to "说明$id",
        "discovery" to discovery,
        "caption" to caption,
    )

    private fun site(
        id: String,
        views: List<Map<String, Any?>>,
        shortName: String? = null,
        photogrammetry: Boolean? = null,
        brief: String? = null,
    ) = mapOf<String, Any?>(
        "id" to id,
        "district" to "陕西 · 西安",
        "name" to "景点$id",
        "shortName" to shortName,
        "lead" to "导语$id",
        "caption" to "展签$id",
        "enterLabel" to "进入",
        "asset" to "scenes/$id.glb",
        "cover" to "covers/$id.jpg",
        "photogrammetry" to photogrammetry,
        "brief" to brief,
        "views" to views,
    )

    private fun catalog(vararg sites: Map<String, Any?>): Map<String, Any?> = mapOf(
        "copy" to mapOf("progress" to "已观察 {seen}/{total}", "complete" to "已参观完"),
        "cities" to listOf(mapOf("id" to "xian", "name" to "西安", "sites" to sites.asList())),
    )

    @Test
    fun parsesSitesViewsDiscoveriesAndLabels() {
        val siteA = site("a", listOf(view("a1", discovery("a1")), view("a2", discovery("a2"))))
        val siteB = site("b", listOf(view("b1", discovery("b1"))))
        val catalog = CatalogParser.parse(catalog(siteA, siteB))

        assertEquals(1, catalog.cities.size)
        val city = catalog.cities.first()
        assertEquals(2, city.sites.size)
        assertEquals(3, city.sites.sumOf { it.views.size })
        assertEquals(3, city.sites.sumOf { it.observationCount })
        assertEquals("已观察 {seen}/{total}", catalog.label("progress"))
    }

    @Test
    fun appliesDefaultsWithoutChangingExistingFallbackBehavior() {
        val siteA = site("a", listOf(view("a1", discovery("a1"), caption = "  ")))
        val catalog = CatalogParser.parse(catalog(siteA))
        val site = catalog.cities.first().sites.first()

        assertEquals("景点a", site.shortName) // shortName 缺省回退 name
        assertEquals("", site.brief) // brief 缺省为空串
        assertFalse(site.photogrammetry) // photogrammetry 缺省 false
        assertNull(site.views.first().caption) // 空白 caption 回退 null
    }

    @Test
    fun countsOnlyDiscoveryViewpointsInCityProgress() {
        val siteA = site("a", listOf(view("a1", discovery("a1")), view("a2", discovery("a2"))))
        val siteB = site("b", listOf(view("b1", null))) // 无看点站位不计入 total
        val catalog = CatalogParser.parse(catalog(siteA, siteB))
        val city = catalog.cities.first()

        val observed: (String) -> Set<String> = { siteId ->
            if (siteId == "a") setOf("a1") else emptySet()
        }
        val (seen, total) = catalog.cityProgress(city, observed)
        assertEquals(1, seen)
        assertEquals(2, total)
    }

    @Test
    fun rejectsChoicesOutsideTwoToThree() {
        val badDiscovery = discovery("x").toMutableMap().apply { put("choices", listOf("唯一")) }
        val badSite = site("x", listOf(view("x1", badDiscovery)))
        assertThrows(IllegalArgumentException::class.java) { CatalogParser.parse(catalog(badSite)) }
    }

    @Test
    fun rejectsAnswerOutsideChoiceIndices() {
        val badDiscovery = discovery("x", answer = 5)
        val badSite = site("x", listOf(view("x1", badDiscovery)))
        assertThrows(IllegalArgumentException::class.java) { CatalogParser.parse(catalog(badSite)) }
    }

    @Test
    fun rejectsSiteWithNoViews() {
        val badSite = site("x", emptyList())
        assertThrows(IllegalArgumentException::class.java) { CatalogParser.parse(catalog(badSite)) }
    }

    @Test
    fun completedCityProgressAppliesCompleteMarker() {
        val siteA = site("a", listOf(view("a1", discovery("a1"))))
        val catalog = CatalogParser.parse(catalog(siteA))
        val city = catalog.cities.first()
        val (seen, total) = catalog.cityProgress(city) { setOf("a1") }
        assertEquals(1, seen)
        assertEquals(1, total)
        assertTrue(seen == total)
    }
}

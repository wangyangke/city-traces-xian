package com.spatialvoyage.xian.data.repository

import android.content.Context
import androidx.compose.runtime.mutableStateMapOf

internal class TourHistory(context: Context) {
    private val preferences = context.getSharedPreferences("observations", Context.MODE_PRIVATE)
    private val completed = mutableStateMapOf<String, Set<String>>()

    fun observed(siteId: String): Set<String> = completed[siteId]
        ?: preferences.getStringSet(siteId, emptySet()).orEmpty().toSet()

    fun record(siteId: String, viewpointId: String) {
        val previous = observed(siteId)
        if (viewpointId in previous) return
        val updated = previous + viewpointId
        completed[siteId] = updated
        preferences.edit().putStringSet(siteId, updated).apply()
    }
}

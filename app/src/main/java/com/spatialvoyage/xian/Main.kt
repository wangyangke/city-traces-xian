package com.spatialvoyage.xian

import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.foundation.dsl.DefaultWindowContainer
import com.pico.spatial.ui.foundation.dsl.Immersion
import com.pico.spatial.ui.foundation.dsl.SpatialAppScope
import com.pico.spatial.ui.foundation.dsl.Stage
import com.spatialvoyage.xian.data.repository.TourHistory
import com.spatialvoyage.xian.domain.model.VoyageCatalog
import com.spatialvoyage.xian.ui.voyage.CatalogScreen
import com.spatialvoyage.xian.ui.voyage.TourScreen

internal fun mainApp(scope: SpatialAppScope, catalog: VoyageCatalog, history: TourHistory) = with(scope) {
    DefaultWindowContainer {
        PicoTheme {
            CatalogScreen(catalog, history, Modifier.windowConstraints(width = 1160.dp, height = 780.dp))
        }
    }

    catalog.cities.flatMap { it.sites }.forEach { site ->
        Stage(id = site.id, immersion = Immersion(100, 100, 100)) {
            PicoTheme { TourScreen(site, catalog, history) }
        }
    }
}

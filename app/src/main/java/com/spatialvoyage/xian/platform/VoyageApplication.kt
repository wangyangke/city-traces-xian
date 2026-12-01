package com.spatialvoyage.xian.platform

import android.app.Application
import com.pico.spatial.ui.foundation.dsl.SpatialAppScope
import com.pico.spatial.ui.foundation.dsl.launch
import com.pico.spatial.ui.platform.stub.SpatialLaunchActivity
import com.spatialvoyage.xian.data.repository.AssetVoyageRepository
import com.spatialvoyage.xian.data.repository.TourHistory
import com.spatialvoyage.xian.domain.model.VoyageCatalog
import com.spatialvoyage.xian.mainApp

class VoyageApplication : Application() {
    private lateinit var catalog: VoyageCatalog
    private lateinit var history: TourHistory

    override fun onCreate() {
        super.onCreate()
        catalog = AssetVoyageRepository(assets).load()
        history = TourHistory(this)
        launch(::entry)
    }

    private fun entry(scope: SpatialAppScope) = mainApp(scope, catalog, history)
}

class LaunchActivity : SpatialLaunchActivity()

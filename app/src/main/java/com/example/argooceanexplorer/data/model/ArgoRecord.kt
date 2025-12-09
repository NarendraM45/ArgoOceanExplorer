package com.example.argooceanexplorer.data.model

import com.google.gson.annotations.SerializedName

data class ArgoRecord(
    @SerializedName("time") val time: String? = null,
    @SerializedName("latitude") val latitude: Double? = null,
    @SerializedName("longitude") val longitude: Double? = null,
    @SerializedName("temp") val temp: Double? = null,
    @SerializedName("psal") val psal: Double? = null,
    @SerializedName("pres") val pres: Double? = null,
    @SerializedName("cycle_number") val cycleNumber: Int? = null,
    @SerializedName("platform_number") val platformNumber: Int? = null,
    @SerializedName("time_qc") val timeQc: Int? = null
)

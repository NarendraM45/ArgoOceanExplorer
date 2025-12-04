package com.example.argooceanexplorer.data.model

data class ArgoRecord(
    val timeUs: Long? = null,
    val latitude: Double? = null,
    val longitude: Double? = null,
    val temp: Double? = null,
    val psal: Double? = null,
    val pres: Double? = null,
    val cycleNumber: Int? = null,
    val platformNumber: Int? = null,
    val timeQc: Int? = null
)

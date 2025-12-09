package com.example.argooceanexplorer.data.arrow

import com.example.argooceanexplorer.data.model.ArgoRecord
import org.apache.arrow.memory.RootAllocator
import org.apache.arrow.vector.VectorSchemaRoot
import org.apache.arrow.vector.ipc.ArrowStreamReader
import java.io.InputStream

object ArrowParser {
    fun parseStream(
        input: InputStream,
        allocator: RootAllocator,
        emit: (ArgoRecord) -> Unit
    ) {
        // Use the explicitly provided (Unsafe) allocator
        ArrowStreamReader(input, allocator).use { reader ->
            val root: VectorSchemaRoot = reader.vectorSchemaRoot
            while (reader.loadNextBatch()) {
                val rowCount = root.rowCount
                
                // --- OPTIMIZATION: Hoist vector lookups OUT of the loop ---
                val timeVec = root.getVector("time")
                val latVec = root.getVector("latitude")
                val lonVec = root.getVector("longitude")
                val tempVec = root.getVector("temp")
                val psalVec = root.getVector("psal")
                val presVec = root.getVector("pres")
                val cycleVec = root.getVector("cycle_number")
                val platformVec = root.getVector("platform_number")
                val timeQcVec = root.getVector("time_qc")

                for (r in 0 until rowCount) {
                    fun getLong(v: org.apache.arrow.vector.FieldVector?) = v?.getObject(r)?.let {
                        when (it) { is Number -> it.toLong(); else -> null }
                    }
                    fun getDouble(v: org.apache.arrow.vector.FieldVector?) = v?.getObject(r)?.let {
                        when (it) { is Number -> it.toDouble(); else -> null }
                    }
                    fun getInt(v: org.apache.arrow.vector.FieldVector?) = v?.getObject(r)?.let {
                        when (it) { is Number -> it.toInt(); else -> null }
                    }

                    val record = ArgoRecord(
                        time = getLong(timeVec)?.let { 
                             // Basic formatting for now - typically Arrow timestamp is micros
                             val seconds = it / 1000000
                             java.time.Instant.ofEpochSecond(seconds).toString()
                        } ?: timeVec?.getObject(r)?.toString(),
                        latitude = getDouble(latVec),
                        longitude = getDouble(lonVec),
                        temp = getDouble(tempVec),
                        psal = getDouble(psalVec),
                        pres = getDouble(presVec),
                        cycleNumber = getInt(cycleVec),
                        platformNumber = getInt(platformVec) ?: getLong(platformVec)?.toInt(),
                        timeQc = getInt(timeQcVec)
                    )
                    emit(record)
                }
            }
        }
    }
}
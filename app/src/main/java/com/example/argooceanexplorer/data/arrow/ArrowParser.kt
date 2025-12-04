package com.example.argooceanexplorer.data.arrow

import com.example.argooceanexplorer.data.model.ArgoRecord
import org.apache.arrow.memory.RootAllocator
import org.apache.arrow.vector.FieldVector
import org.apache.arrow.vector.VectorSchemaRoot
import org.apache.arrow.vector.ipc.ArrowStreamReader
import java.io.InputStream

object ArrowParser {

    /**
     * Parse Arrow IPC from the input stream and call emit(row) for each parsed ArgoRecord.
     * This method will close the reader but NOT close the input stream (caller can close ResponseBody).
     */
    fun parseStream(input: InputStream, allocator: RootAllocator = RootAllocator(), emit: (ArgoRecord) -> Unit) {
        ArrowStreamReader(input, allocator).use { reader ->
            val root: VectorSchemaRoot = reader.vectorSchemaRoot
            while (reader.loadNextBatch()) {
                val rowCount = root.rowCount
                for (r in 0 until rowCount) {
                    // Safe generic extraction using FieldVector.getObject
                    val timeVec = root.getVector("time")
                    val latVec = root.getVector("latitude")
                    val lonVec = root.getVector("longitude")
                    val tempVec = root.getVector("temp")
                    val psalVec = root.getVector("psal")
                    val presVec = root.getVector("pres")
                    val cycleVec = root.getVector("cycle_number")
                    val platformVec = root.getVector("platform_number")
                    val timeQcVec = root.getVector("time_qc")

                    // inside ArrowParser.parseStream(...) — replace the record creation block with this:
                    fun getLong(v: FieldVector?) = v?.getObject(r)?.let {
                        when (it) {
                            is Number -> it.toLong()
                            else -> null
                        }
                    }

                    fun getDouble(v: FieldVector?) = v?.getObject(r)?.let {
                        when (it) {
                            is Number -> it.toDouble()
                            else -> null
                        }
                    }

                    fun getInt(v: FieldVector?) = v?.getObject(r)?.let {
                        when (it) {
                            is Number -> it.toInt()
                            else -> null
                        }
                    }

                    val record = ArgoRecord(
                        timeUs = getLong(timeVec),
                        latitude = getDouble(latVec),
                        longitude = getDouble(lonVec),
                        temp = getDouble(tempVec),
                        psal = getDouble(psalVec),
                        pres = getDouble(presVec),
                        // use getInt/getLong appropriately for integer fields
                        cycleNumber = getInt(cycleVec),
                        platformNumber = getInt(platformVec) ?: getLong(platformVec)?.toInt(),
                        timeQc = getInt(timeQcVec)
                    )

                    emit(record)
                }
            }
            // ArrowStreamReader.use closes root and reader; allocator should be closed by caller if necessary
        }
    }
}

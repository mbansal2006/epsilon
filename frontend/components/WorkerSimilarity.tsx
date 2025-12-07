'use client'

import { useState, useEffect } from 'react'
import axios from 'axios'
import WorkerCard from './WorkerCard'
import { Users, Sparkles } from 'lucide-react'

interface Worker {
  user_id: string
  name: string
  description: string
  aht: number
  num_sessions: number
  num_tasks: number
  total_duration: number
  languages: string[]
  tasks: any[]
  last_updated: string
}

interface SimilarWorker {
  worker: Worker
  similarity: number
}

export default function WorkerSimilarity() {
  const [allWorkers, setAllWorkers] = useState<Worker[]>([])
  const [selectedWorkerId, setSelectedWorkerId] = useState<string>('')
  const [similarWorkers, setSimilarWorkers] = useState<SimilarWorker[]>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    // Load all workers on mount
    axios.get('/api/workers')
      .then(res => setAllWorkers(res.data.workers))
      .catch(err => console.error('Error loading workers:', err))
  }, [])

  const handleFindSimilar = async () => {
    if (!selectedWorkerId) {
      alert('Please select a worker first')
      return
    }

    setLoading(true)
    try {
      const response = await axios.post('/api/workers/similar', {
        worker_id: selectedWorkerId,
        top_k: 5
      })

      setSimilarWorkers(response.data.similar_workers)
    } catch (error: any) {
      console.error('Error finding similar workers:', error)
      alert(error.response?.data?.error || 'Error finding similar workers')
    } finally {
      setLoading(false)
    }
  }

  const selectedWorker = allWorkers.find(w => w.user_id === selectedWorkerId)

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-lg shadow-lg p-6">
        <h2 className="text-2xl font-bold text-gray-900 mb-4">
          Find Similar Workers
        </h2>
        <p className="text-gray-600 mb-4">
          Use cosine similarity on worker embeddings to find workers with similar skillsets and work patterns.
        </p>

        {/* Worker Selection */}
        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Select a Worker
          </label>
          <select
            value={selectedWorkerId}
            onChange={(e) => setSelectedWorkerId(e.target.value)}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-gray-900 bg-white"
          >
            <option value="">Choose a worker...</option>
            {allWorkers.map(worker => (
              <option key={worker.user_id} value={worker.user_id}>
                {worker.name} ({worker.user_id}) - {worker.num_tasks} tasks
              </option>
            ))}
          </select>
        </div>

        <button
          onClick={handleFindSimilar}
          disabled={loading || !selectedWorkerId}
          className="w-full px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center justify-center gap-2"
        >
          {loading ? (
            <>
              <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white"></div>
              Finding similar workers...
            </>
          ) : (
            <>
              <Sparkles className="w-5 h-5" />
              Find Similar Workers
            </>
          )}
        </button>
      </div>

      {/* Selected Worker */}
      {selectedWorker && (
        <div>
          <h3 className="text-lg font-semibold text-gray-900 mb-3">Selected Worker</h3>
          <WorkerCard worker={selectedWorker} showTasks={true} />
        </div>
      )}

      {/* Similar Workers */}
      {similarWorkers.length > 0 && (
        <div>
          <div className="flex items-center gap-2 mb-4">
            <Users className="w-6 h-6 text-blue-600" />
            <h2 className="text-2xl font-bold text-gray-900">
              Similar Workers ({similarWorkers.length})
            </h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {similarWorkers.map((similar, index) => (
              <div key={similar.worker.user_id} className="relative">
                <WorkerCard worker={similar.worker} showTasks={true} />
                <div className="absolute top-4 right-4 bg-green-600 text-white rounded-full w-8 h-8 flex items-center justify-center text-sm font-bold">
                  {index + 1}
                </div>
                <div className="mt-2 text-xs text-gray-600 text-center">
                  Similarity: {(similar.similarity * 100).toFixed(1)}%
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

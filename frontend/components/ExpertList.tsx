'use client'

import { useState, useEffect } from 'react'
import axios from 'axios'
import ExpertCard from './ExpertCard'
import { Search, Filter } from 'lucide-react'

interface Expert {
  name: string
  type: string
  languages: string[]
  aht: number
  claimed_count: number
  completed_count: number
  signed_off_count: number
}

export default function ExpertList() {
  const [experts, setExperts] = useState<Expert[]>([])
  const [filteredExperts, setFilteredExperts] = useState<Expert[]>([])
  const [searchTerm, setSearchTerm] = useState('')
  const [filterType, setFilterType] = useState<string>('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    axios.get('/api/experts')
      .then(res => {
        setExperts(res.data.experts)
        setFilteredExperts(res.data.experts)
        setLoading(false)
      })
      .catch(err => {
        console.error('Error loading experts:', err)
        setLoading(false)
      })
  }, [])

  useEffect(() => {
    let filtered = experts

    if (searchTerm) {
      filtered = filtered.filter(expert =>
        expert.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
        expert.languages.some(lang => lang.toLowerCase().includes(searchTerm.toLowerCase()))
      )
    }

    if (filterType) {
      filtered = filtered.filter(expert => expert.type === filterType)
    }

    setFilteredExperts(filtered)
  }, [searchTerm, filterType, experts])

  const calculatePerformanceScore = (expert: Expert) => {
    const completionRate = expert.completed_count / Math.max(expert.claimed_count, 1)
    const signoffRate = expert.signed_off_count / Math.max(expert.completed_count, 1)
    const efficiency = 1 / Math.max(expert.aht, 0.1)
    return (completionRate * 0.4 + signoffRate * 0.4 + efficiency * 0.2) * 100
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Filters */}
      <div className="bg-white rounded-lg shadow-lg p-6">
        <div className="flex flex-col md:flex-row gap-4">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-5 h-5" />
            <input
              type="text"
              placeholder="Search by name or language..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent text-gray-900 bg-white"
            />
          </div>
          <div className="flex items-center gap-2">
            <Filter className="w-5 h-5 text-gray-600" />
            <select
              value={filterType}
              onChange={(e) => setFilterType(e.target.value)}
              className="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent text-gray-900 bg-white"
            >
              <option value="">All Types</option>
              <option value="Writer">Writer</option>
              <option value="Reviewer">Reviewer</option>
            </select>
          </div>
        </div>
        <p className="text-sm text-gray-600 mt-4">
          Showing {filteredExperts.length} of {experts.length} experts
        </p>
      </div>

      {/* Expert Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filteredExperts.map(expert => {
          const performanceScore = calculatePerformanceScore(expert)
          const matchScore = performanceScore / 100
          const languageMatchScore = 1 // All languages shown in list view

          return (
            <ExpertCard
              key={expert.name}
              expert={expert}
              matchScore={matchScore}
              languageMatchScore={languageMatchScore}
              performanceScore={performanceScore}
              predictedPerformance={{
                predicted_score: performanceScore,
                predicted_aht: expert.aht,
                confidence: performanceScore >= 80 ? 'high' : performanceScore >= 50 ? 'medium' : 'low'
              }}
              rank={0}
            />
          )
        })}
      </div>

      {filteredExperts.length === 0 && (
        <div className="text-center py-12 bg-white rounded-lg shadow-lg">
          <p className="text-gray-600">No experts found matching your criteria.</p>
        </div>
      )}
    </div>
  )
}

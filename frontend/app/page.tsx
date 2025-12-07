'use client'

import { useState, useEffect } from 'react'
import ExpertMatcher from '@/components/ExpertMatcher'
import AnalyticsDashboard from '@/components/AnalyticsDashboard'
import ExpertList from '@/components/ExpertList'
import WorkerMatcher from '@/components/WorkerMatcher'
import { Search, BarChart3, Users, UserCheck, Video } from 'lucide-react'
import RecordingInterface from '@/components/RecordingInterface'

export default function Home() {
  const [activeTab, setActiveTab] = useState<'match' | 'analytics' | 'experts' | 'workers' | 'recording'>('workers')
  const [analyticsData, setAnalyticsData] = useState<any>(null)

  useEffect(() => {
    // Load analytics on mount
    fetch('/api/analytics/summary')
      .then(res => res.json())
      .then(data => setAnalyticsData(data))
      .catch(err => console.error('Error loading analytics:', err))
  }, [])

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-purple-50">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <header className="mb-8">
          <h1 className="text-4xl font-bold text-gray-900 mb-2">
            Worker Management System
          </h1>
          <p className="text-lg text-gray-600">
            Manage workers, track AHT, and match by skills using vision model insights
          </p>
        </header>

        {/* Navigation Tabs */}
        <div className="mb-8 flex space-x-4 border-b border-gray-200">
          <button
            onClick={() => setActiveTab('workers')}
            className={`px-6 py-3 font-medium transition-colors ${
              activeTab === 'workers'
                ? 'text-blue-600 border-b-2 border-blue-600'
                : 'text-gray-600 hover:text-gray-900'
            }`}
          >
            <UserCheck className="inline-block mr-2 w-5 h-5" />
            Workers
          </button>
          <button
            onClick={() => setActiveTab('match')}
            className={`px-6 py-3 font-medium transition-colors ${
              activeTab === 'match'
                ? 'text-blue-600 border-b-2 border-blue-600'
                : 'text-gray-600 hover:text-gray-900'
            }`}
          >
            <Search className="inline-block mr-2 w-5 h-5" />
            Match Experts
          </button>
          <button
            onClick={() => setActiveTab('analytics')}
            className={`px-6 py-3 font-medium transition-colors ${
              activeTab === 'analytics'
                ? 'text-blue-600 border-b-2 border-blue-600'
                : 'text-gray-600 hover:text-gray-900'
            }`}
          >
            <BarChart3 className="inline-block mr-2 w-5 h-5" />
            Analytics
          </button>
          <button
            onClick={() => setActiveTab('experts')}
            className={`px-6 py-3 font-medium transition-colors ${
              activeTab === 'experts'
                ? 'text-blue-600 border-b-2 border-blue-600'
                : 'text-gray-600 hover:text-gray-900'
            }`}
          >
            <Users className="inline-block mr-2 w-5 h-5" />
            All Experts
          </button>
          <button
            onClick={() => setActiveTab('recording')}
            className={`px-6 py-3 font-medium transition-colors ${
              activeTab === 'recording'
                ? 'text-blue-600 border-b-2 border-blue-600'
                : 'text-gray-600 hover:text-gray-900'
            }`}
          >
            <Video className="inline-block mr-2 w-5 h-5" />
            Recording
          </button>
        </div>

        {/* Content */}
        <div className="mt-8">
          {activeTab === 'workers' && <WorkerMatcher />}
          {activeTab === 'match' && <ExpertMatcher />}
          {activeTab === 'analytics' && <AnalyticsDashboard data={analyticsData} />}
          {activeTab === 'experts' && <ExpertList />}
          {activeTab === 'recording' && <RecordingInterface />}
        </div>
      </div>
    </main>
  )
}

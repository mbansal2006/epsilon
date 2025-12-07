'use client'

import { useState, useEffect } from 'react'
import axios from 'axios'
import { User, Code, Clock, CheckCircle, TrendingDown, TrendingUp, Video, ChevronDown, ChevronUp } from 'lucide-react'

interface Task {
  trajectory_id: string
  task_description: string
  duration: number
  num_actions: number
  start_time: number
  end_time: number
}

interface WorkerCardProps {
  worker: {
    user_id: string
    name: string
    description: string
    aht: number
    num_sessions: number
    num_tasks: number
    total_duration: number
    languages: string[]
    tasks: Task[]
    last_updated: string
  }
  showTasks?: boolean
}

export default function WorkerCard({ worker, showTasks = false }: WorkerCardProps) {
  const [showWorkflows, setShowWorkflows] = useState(false)
  const [workflows, setWorkflows] = useState<any[]>([])
  const [loadingWorkflows, setLoadingWorkflows] = useState(false)

  const formatDuration = (seconds: number) => {
    if (seconds < 60) {
      return `${seconds.toFixed(1)}s`
    } else if (seconds < 3600) {
      return `${(seconds / 60).toFixed(1)}min`
    } else {
      return `${(seconds / 3600).toFixed(2)}hrs`
    }
  }

  const loadWorkflows = async () => {
    if (workflows.length > 0) {
      setShowWorkflows(!showWorkflows)
      return
    }
    
    setLoadingWorkflows(true)
    try {
      const response = await axios.get(`/api/workers/${worker.user_id}/workflows`)
      setWorkflows(response.data.workflows || [])
      setShowWorkflows(true)
    } catch (error) {
      console.error('Error loading workflows:', error)
    } finally {
      setLoadingWorkflows(false)
    }
  }

  const getAHTTrend = () => {
    if (worker.num_tasks < 2) return null
    
    // Simple trend: compare recent tasks to older ones
    const sortedTasks = [...worker.tasks].sort((a, b) => b.start_time - a.start_time)
    const recentTasks = sortedTasks.slice(0, Math.min(3, sortedTasks.length))
    const olderTasks = sortedTasks.slice(3, Math.min(6, sortedTasks.length))
    
    if (olderTasks.length === 0) return null
    
    const recentAvg = recentTasks.reduce((sum, t) => sum + t.duration, 0) / recentTasks.length
    const olderAvg = olderTasks.reduce((sum, t) => sum + t.duration, 0) / olderTasks.length
    
    if (recentAvg < olderAvg * 0.9) {
      return 'improving'
    } else if (recentAvg > olderAvg * 1.1) {
      return 'declining'
    }
    return 'stable'
  }

  const trend = getAHTTrend()

  return (
    <div className="bg-white rounded-lg shadow-lg p-6 hover:shadow-xl transition-shadow border-l-4 border-blue-500">
      {/* Header */}
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 bg-blue-600 text-white rounded-full flex items-center justify-center font-bold">
            <User className="w-6 h-6" />
          </div>
          <div>
            <h3 className="text-xl font-bold text-gray-900">{worker.name}</h3>
            <p className="text-sm text-gray-600">ID: {worker.user_id}</p>
          </div>
        </div>
        {trend && (
          <div className={`flex items-center gap-1 px-2 py-1 rounded ${
            trend === 'improving' ? 'bg-green-100 text-green-800' :
            trend === 'declining' ? 'bg-red-100 text-red-800' :
            'bg-gray-100 text-gray-800'
          }`}>
            {trend === 'improving' ? (
              <TrendingDown className="w-4 h-4" />
            ) : trend === 'declining' ? (
              <TrendingUp className="w-4 h-4" />
            ) : null}
            <span className="text-xs font-semibold capitalize">{trend}</span>
          </div>
        )}
      </div>

      {/* Description */}
      <div className="mb-4">
        <p className="text-sm text-gray-700 line-clamp-2">{worker.description}</p>
      </div>

      {/* Languages */}
      {worker.languages.length > 0 && (
        <div className="mb-4">
          <div className="flex items-center gap-2 mb-2">
            <Code className="w-4 h-4 text-gray-600" />
            <span className="text-sm font-medium text-gray-700">Skills</span>
          </div>
          <div className="flex flex-wrap gap-1">
            {worker.languages.map(lang => (
              <span
                key={lang}
                className="px-2 py-1 bg-blue-100 text-blue-800 rounded text-xs font-medium"
              >
                {lang}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Metrics */}
      <div className="grid grid-cols-3 gap-3 mb-4">
        <div className="bg-gray-50 rounded p-3">
          <div className="flex items-center gap-1 mb-1">
            <Clock className="w-4 h-4 text-gray-600" />
            <span className="text-xs text-gray-600">AHT</span>
          </div>
          <p className="text-lg font-bold text-gray-900">
            {formatDuration(worker.aht)}
          </p>
          <p className="text-xs text-gray-500">
            {worker.num_tasks > 0 ? `from ${worker.num_tasks} tasks` : 'No data'}
          </p>
        </div>
        <div className="bg-gray-50 rounded p-3">
          <div className="flex items-center gap-1 mb-1">
            <CheckCircle className="w-4 h-4 text-gray-600" />
            <span className="text-xs text-gray-600">Tasks</span>
          </div>
          <p className="text-lg font-bold text-gray-900">
            {worker.num_tasks}
          </p>
          <p className="text-xs text-gray-500">
            {worker.num_sessions} sessions
          </p>
        </div>
        <div className="bg-gray-50 rounded p-3">
          <div className="flex items-center gap-1 mb-1">
            <Clock className="w-4 h-4 text-gray-600" />
            <span className="text-xs text-gray-600">Total Time</span>
          </div>
          <p className="text-lg font-bold text-gray-900">
            {formatDuration(worker.total_duration)}
          </p>
        </div>
      </div>

      {/* Task List */}
      {showTasks && worker.tasks.length > 0 && (
        <div className="mt-4 pt-4 border-t border-gray-200">
          <h4 className="text-sm font-semibold text-gray-700 mb-2">Recent Tasks</h4>
          <div className="space-y-2 max-h-48 overflow-y-auto">
            {worker.tasks.slice(0, 5).map((task, idx) => (
              <div key={task.trajectory_id || idx} className="bg-gray-50 rounded p-2">
                <p className="text-xs text-gray-800 font-medium">{task.task_description}</p>
                <div className="flex items-center gap-2 mt-1 text-xs text-gray-500">
                  <span>{formatDuration(task.duration)}</span>
                  <span>•</span>
                  <span>{task.num_actions} actions</span>
                </div>
              </div>
            ))}
            {worker.tasks.length > 5 && (
              <p className="text-xs text-gray-500 text-center">
                +{worker.tasks.length - 5} more tasks
              </p>
            )}
          </div>
        </div>
      )}

      {/* Vision Pipeline Workflows */}
      {showTasks && worker.num_sessions > 0 && (
        <div className="mt-4 pt-4 border-t border-gray-200">
          <button
            onClick={loadWorkflows}
            disabled={loadingWorkflows}
            className="w-full flex items-center justify-between text-sm font-semibold text-gray-700 hover:text-blue-600 transition-colors"
          >
            <div className="flex items-center gap-2">
              <Video className="w-4 h-4" />
              <span>Recorded Workflows ({worker.num_sessions} sessions)</span>
            </div>
            {loadingWorkflows ? (
              <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600"></div>
            ) : showWorkflows ? (
              <ChevronUp className="w-4 h-4" />
            ) : (
              <ChevronDown className="w-4 h-4" />
            )}
          </button>
          
          {showWorkflows && workflows.length > 0 && (
            <div className="mt-3 space-y-2 max-h-64 overflow-y-auto">
              {workflows.slice(0, 5).map((workflow, idx) => (
                <div key={workflow.trajectory_id || idx} className="bg-blue-50 rounded p-3 border border-blue-200">
                  <p className="text-xs text-gray-800 font-medium mb-1">{workflow.task_description}</p>
                  <div className="flex items-center gap-2 text-xs text-gray-600">
                    <span>{formatDuration(workflow.duration)}</span>
                    <span>•</span>
                    <span>{workflow.num_actions} actions</span>
                    {workflow.frames && workflow.frames.length > 0 && (
                      <>
                        <span>•</span>
                        <span className="text-blue-600">{workflow.frames.length} frames</span>
                      </>
                    )}
                  </div>
                </div>
              ))}
              {workflows.length > 5 && (
                <p className="text-xs text-gray-500 text-center">
                  +{workflows.length - 5} more workflows
                </p>
              )}
            </div>
          )}
          
          {showWorkflows && workflows.length === 0 && !loadingWorkflows && (
            <p className="text-xs text-gray-500 mt-2">No workflow data available yet</p>
          )}
        </div>
      )}
    </div>
  )
}

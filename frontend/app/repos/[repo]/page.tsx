'use client'

import { useState, useEffect } from 'react'
import { useParams, useRouter } from 'next/navigation'
import Link from 'next/link'
import {
  Github,
  GitBranch,
  AlertCircle,
  CheckCircle,
  Clock,
  TrendingUp,
  MessageSquare,
  Activity,
  ArrowLeft,
  ExternalLink,
  Zap,
  Code,
  FileCode,
  BarChart3,
  Plus,
  X
} from 'lucide-react'
import AnalyticsView from '../../components/AnalyticsView'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080/api/v1'

interface RepositoryActivity {
  repo_full_name: string
  analysis?: any
  issues: any[]
  pull_requests: any[]
  clusters: any[]
  feedback: any[]
  activity_timeline: any[]
  stages: {
    feedback_collection: { status: string; count: number }
    clustering: { status: string; count: number }
    issue_synthesis: { status: string; count: number }
    issue_creation: { status: string; count: number }
    code_generation: { status: string; count: number }
    pr_creation: { status: string; count: number }
  }
  statistics: {
    total_issues: number
    total_prs: number
    total_clusters: number
    total_feedback: number
    open_issues: number
    open_prs: number
    pending_clusters: number
  }
}

export default function RepositoryDetailPage() {
  const params = useParams()
  const router = useRouter()
  const repoFullName = decodeURIComponent(params.repo as string)
  const [activity, setActivity] = useState<RepositoryActivity | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<'overview' | 'analytics' | 'activity' | 'issues' | 'prs'>('overview')
  const [isMonitorModalOpen, setIsMonitorModalOpen] = useState(false)
  const [monitoringPlatform, setMonitoringPlatform] = useState('linkedin')
  const [postUrl, setPostUrl] = useState('')
  const [isMonitoring, setIsMonitoring] = useState(false)
  const [monitoringStatus, setMonitoringStatus] = useState<{ type: 'success' | 'error' | 'warning', message: string } | null>(null)

  useEffect(() => {
    fetchActivity()
    // Refresh every 30 seconds
    const interval = setInterval(fetchActivity, 30000)
    return () => clearInterval(interval)
  }, [repoFullName])

  const fetchActivity = async () => {
    try {
      setIsLoading(true)
      const response = await fetch(
        `${API_BASE_URL}/repositories/${encodeURIComponent(repoFullName)}/activity`,
        { credentials: 'include' }
      )

      if (!response.ok) {
        if (response.status === 401) {
          router.push('/')
          return
        }
        throw new Error('Failed to fetch repository activity')
      }

      const data = await response.json()
      setActivity(data)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred')
    } finally {
      setIsLoading(false)
    }
  }

  const handleMonitorPost = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!postUrl) return

    try {
      setIsMonitoring(true)
      setMonitoringStatus(null)

      const response = await fetch(`${API_BASE_URL}/social/monitor`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          post_id: postUrl,
          repo_full_name: repoFullName,
          platform: monitoringPlatform
        }),
        credentials: 'include'
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Failed to start monitoring')
      }

      setMonitoringStatus({
        type: data.status === 'warning' ? 'warning' : 'success',
        message: data.message || `Successfully started monitoring ${monitoringPlatform} post!`
      })

      if (data.status !== 'warning') {
        setPostUrl('')
        setTimeout(() => setIsMonitorModalOpen(false), 3000)
      }

      // Refresh activity to show new feedback/events
      fetchActivity()
    } catch (err) {
      setMonitoringStatus({
        type: 'error',
        message: err instanceof Error ? err.message : 'An error occurred'
      })
    } finally {
      setIsMonitoring(false)
    }
  }

  if (isLoading && !activity) {
    return (
      <div className="min-h-screen bg-black text-white flex items-center justify-center">
        <div className="text-center">
          <div className="w-8 h-8 border-2 border-white/20 border-t-white rounded-full animate-spin mx-auto mb-4" />
          <p className="text-white/60">Loading repository activity...</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="min-h-screen bg-black text-white flex items-center justify-center">
        <div className="text-center">
          <p className="text-red-400 mb-4">{error}</p>
          <button
            onClick={() => router.push('/dashboard')}
            className="px-4 py-2 bg-white text-black rounded-lg hover:bg-white/90"
          >
            Back to Dashboard
          </button>
        </div>
      </div>
    )
  }

  if (!activity) return null

  return (
    <div className="min-h-screen bg-black text-white">
      {/* Header */}
      <header className="bg-white/5 backdrop-blur-sm border-b border-white/10 sticky top-0 z-50">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <Link
                href="/dashboard"
                className="p-2 hover:bg-white/10 rounded-lg transition-colors"
              >
                <ArrowLeft className="w-5 h-5" />
              </Link>
              <div className="flex items-center gap-3">
                <Github className="w-6 h-6" />
                <h1 className="text-xl font-bold">{activity.repo_full_name}</h1>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <button
                onClick={() => setIsMonitorModalOpen(true)}
                className="flex items-center gap-2 px-4 py-2 bg-white text-black hover:bg-white/90 rounded-lg transition-colors font-semibold"
              >
                <Plus className="w-4 h-4" />
                <span>Monitor New Post</span>
              </button>
              <a
                href={`https://github.com/${activity.repo_full_name}`}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-2 px-4 py-2 bg-white/10 hover:bg-white/20 rounded-lg transition-colors"
              >
                <span>View on GitHub</span>
                <ExternalLink className="w-4 h-4" />
              </a>
            </div>
          </div>
        </div>
      </header>

      <div className="container mx-auto px-4 py-8">
        {/* Statistics Cards */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          <StatCard
            icon={<AlertCircle className="w-5 h-5" />}
            label="Issues"
            value={activity.statistics.total_issues}
            subValue={`${activity.statistics.open_issues} open`}
            color="blue"
          />
          <StatCard
            icon={<GitBranch className="w-5 h-5" />}
            label="Pull Requests"
            value={activity.statistics.total_prs}
            subValue={`${activity.statistics.open_prs} open`}
            color="green"
          />
          <StatCard
            icon={<MessageSquare className="w-5 h-5" />}
            label="Feedback"
            value={activity.statistics.total_feedback}
            subValue={`${activity.statistics.total_clusters} clusters`}
            color="purple"
          />
          <StatCard
            icon={<Activity className="w-5 h-5" />}
            label="Activity"
            value={activity.activity_timeline.length}
            subValue="events"
            color="orange"
          />
        </div>

        {/* Tabs */}
        <div className="flex gap-4 mb-6 border-b border-white/10">
          <TabButton
            active={activeTab === 'overview'}
            onClick={() => setActiveTab('overview')}
            icon={<TrendingUp className="w-4 h-4" />}
            label="Overview"
          />
          <TabButton
            active={activeTab === 'analytics'}
            onClick={() => setActiveTab('analytics')}
            icon={<BarChart3 className="w-4 h-4" />}
            label="Analytics"
          />
          <TabButton
            active={activeTab === 'activity'}
            onClick={() => setActiveTab('activity')}
            icon={<Activity className="w-4 h-4" />}
            label="Activity Timeline"
          />
          <TabButton
            active={activeTab === 'issues'}
            onClick={() => setActiveTab('issues')}
            icon={<AlertCircle className="w-4 h-4" />}
            label={`Issues (${activity.issues.length})`}
          />
          <TabButton
            active={activeTab === 'prs'}
            onClick={() => setActiveTab('prs')}
            icon={<GitBranch className="w-4 h-4" />}
            label={`PRs (${activity.pull_requests.length})`}
          />
        </div>

        {/* Content */}
        <div className="bg-white/5 backdrop-blur-sm border border-white/10 rounded-lg p-6">
          {activeTab === 'overview' && <OverviewTab activity={activity} />}
          {activeTab === 'analytics' && (
            <AnalyticsView
              repoFullName={repoFullName}
              statistics={activity.statistics}
              feedback={activity.feedback}
            />
          )}
          {activeTab === 'activity' && <ActivityTab timeline={activity.activity_timeline} />}
          {activeTab === 'issues' && <IssuesTab issues={activity.issues} />}
          {activeTab === 'prs' && <PRsTab prs={activity.pull_requests} />}
        </div>
      </div>

      {/* Monitor Modal */}
      {isMonitorModalOpen && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm">
          <div className="bg-[#111] border border-white/10 rounded-xl w-full max-w-lg overflow-hidden shadow-2xl animate-in fade-in zoom-in duration-200">
            <div className="flex items-center justify-between p-6 border-b border-white/10">
              <h2 className="text-xl font-bold flex items-center gap-2">
                <Activity className="w-5 h-5 text-blue-400" />
                Monitor New Post
              </h2>
              <button
                onClick={() => setIsMonitorModalOpen(false)}
                className="p-2 hover:bg-white/5 rounded-lg transition-colors"
                disabled={isMonitoring}
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleMonitorPost} className="p-6 space-y-6">
              <div>
                <label className="block text-sm font-medium text-white/60 mb-2">
                  Select Platform
                </label>
                <div className="grid grid-cols-3 gap-3">
                  {['linkedin', 'twitter', 'reddit'].map((p) => (
                    <button
                      key={p}
                      type="button"
                      onClick={() => setMonitoringPlatform(p)}
                      className={`py-3 px-4 rounded-lg border text-sm font-medium transition-all ${monitoringPlatform === p
                          ? 'bg-blue-500/20 border-blue-500 text-blue-400'
                          : 'bg-white/5 border-white/10 text-white/60 hover:border-white/20'
                        }`}
                    >
                      {p.charAt(0).toUpperCase() + p.slice(1)}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-white/60 mb-2">
                  Post URL
                </label>
                <input
                  type="url"
                  placeholder={`Paste ${monitoringPlatform} post link here...`}
                  value={postUrl}
                  onChange={(e) => setPostUrl(e.target.value)}
                  className="w-full bg-white/5 border border-white/10 rounded-lg py-3 px-4 focus:outline-none focus:border-blue-500 transition-colors"
                  required
                />
                <p className="mt-2 text-xs text-white/40">
                  {monitoringPlatform === 'linkedin'
                    ? "Enter the full LinkedIn activity URL."
                    : `Enter the direct link to the ${monitoringPlatform} thread.`}
                </p>
              </div>

              {monitoringStatus && (
                <div className={`p-4 rounded-lg text-sm ${monitoringStatus.type === 'success' ? 'bg-green-500/10 text-green-400 border border-green-500/20' :
                    monitoringStatus.type === 'warning' ? 'bg-yellow-500/10 text-yellow-400 border border-yellow-500/20' :
                      'bg-red-500/10 text-red-400 border border-red-500/20'
                  }`}>
                  {monitoringStatus.message}
                </div>
              )}

              <div className="flex justify-end gap-3 pt-4">
                <button
                  type="button"
                  onClick={() => setIsMonitorModalOpen(false)}
                  className="px-6 py-2.5 rounded-lg border border-white/10 hover:bg-white/5 transition-colors"
                  disabled={isMonitoring}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isMonitoring || !postUrl}
                  className="px-6 py-2.5 rounded-lg bg-blue-600 hover:bg-blue-700 disabled:bg-blue-600/50 disabled:cursor-not-allowed transition-colors font-semibold flex items-center gap-2"
                >
                  {isMonitoring ? (
                    <>
                      <div className="w-4 h-4 border-2 border-white/20 border-t-white rounded-full animate-spin" />
                      Processing...
                    </>
                  ) : (
                    'Start Monitoring'
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

function StatCard({ icon, label, value, subValue, color }: {
  icon: React.ReactNode
  label: string
  value: number
  subValue: string
  color: 'blue' | 'green' | 'purple' | 'orange'
}) {
  const colorClasses = {
    blue: 'bg-blue-500/10 border-blue-500/20 text-blue-400',
    green: 'bg-green-500/10 border-green-500/20 text-green-400',
    purple: 'bg-purple-500/10 border-purple-500/20 text-purple-400',
    orange: 'bg-orange-500/10 border-orange-500/20 text-orange-400',
  }

  return (
    <div className={`border rounded-lg p-4 ${colorClasses[color]}`}>
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2">
          {icon}
          <span className="text-sm text-white/60">{label}</span>
        </div>
      </div>
      <div className="text-2xl font-bold text-white mb-1">{value}</div>
      <div className="text-xs text-white/40">{subValue}</div>
    </div>
  )
}

function TabButton({ active, onClick, icon, label }: {
  active: boolean
  onClick: () => void
  icon: React.ReactNode
  label: string
}) {
  return (
    <button
      onClick={onClick}
      className={`flex items-center gap-2 px-4 py-2 border-b-2 transition-colors ${active
        ? 'border-white text-white'
        : 'border-transparent text-white/60 hover:text-white/80'
        }`}
    >
      {icon}
      <span>{label}</span>
    </button>
  )
}

function OverviewTab({ activity }: { activity: RepositoryActivity }) {
  return (
    <div className="space-y-6">
      {/* Pipeline Stages */}
      <div>
        <h2 className="text-xl font-semibold mb-4 text-white">Pipeline Stages</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <StageCard
            stage="Feedback Collection"
            status={activity.stages.feedback_collection.status}
            count={activity.stages.feedback_collection.count}
            icon={<MessageSquare className="w-5 h-5" />}
          />
          <StageCard
            stage="Clustering"
            status={activity.stages.clustering.status}
            count={activity.stages.clustering.count}
            icon={<Zap className="w-5 h-5" />}
          />
          <StageCard
            stage="Issue Synthesis"
            status={activity.stages.issue_synthesis.status}
            count={activity.stages.issue_synthesis.count}
            icon={<FileCode className="w-5 h-5" />}
          />
          <StageCard
            stage="Issue Creation"
            status={activity.stages.issue_creation.status}
            count={activity.stages.issue_creation.count}
            icon={<AlertCircle className="w-5 h-5" />}
          />
          <StageCard
            stage="Code Generation"
            status={activity.stages.code_generation.status}
            count={activity.stages.code_generation.count}
            icon={<Code className="w-5 h-5" />}
          />
          <StageCard
            stage="PR Creation"
            status={activity.stages.pr_creation.status}
            count={activity.stages.pr_creation.count}
            icon={<GitBranch className="w-5 h-5" />}
          />
        </div>
      </div>

      {/* Repository Analysis */}
      {activity.analysis && (
        <div>
          <h2 className="text-xl font-semibold mb-4 text-white">Repository Analysis</h2>
          <div className="bg-white/5 border border-white/10 rounded-lg p-4">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div>
                <div className="text-sm text-white/60 mb-1">Primary Language</div>
                <div className="text-white font-semibold">{activity.analysis.primary_language || 'N/A'}</div>
              </div>
              <div>
                <div className="text-sm text-white/60 mb-1">Framework</div>
                <div className="text-white font-semibold">{activity.analysis.framework || 'N/A'}</div>
              </div>
              <div>
                <div className="text-sm text-white/60 mb-1">Build System</div>
                <div className="text-white font-semibold">{activity.analysis.build_system || 'N/A'}</div>
              </div>
              <div>
                <div className="text-sm text-white/60 mb-1">Test Framework</div>
                <div className="text-white font-semibold">{activity.analysis.test_framework || 'N/A'}</div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Recent Activity Preview */}
      <div>
        <h2 className="text-xl font-semibold mb-4 text-white">Recent Activity</h2>
        <div className="space-y-2">
          {activity.activity_timeline.slice(0, 5).map((item, idx) => (
            <ActivityItem key={idx} item={item} />
          ))}
        </div>
      </div>
    </div>
  )
}

function StageCard({ stage, status, count, icon }: {
  stage: string
  status: string
  count: number
  icon: React.ReactNode
}) {
  const statusColor = status === 'active' ? 'text-green-400' : 'text-white/40'

  return (
    <div className="bg-white/5 border border-white/10 rounded-lg p-4">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2 text-white/60">
          {icon}
          <span className="text-sm font-medium">{stage}</span>
        </div>
        <div className={`text-xs font-semibold ${statusColor}`}>
          {status === 'active' ? '●' : '○'} {status}
        </div>
      </div>
      <div className="text-2xl font-bold text-white">{count}</div>
    </div>
  )
}

function ActivityTab({ timeline }: { timeline: any[] }) {
  const formatDate = (dateStr: string) => {
    if (!dateStr) return 'Unknown'
    try {
      const date = new Date(dateStr)
      return date.toLocaleString()
    } catch {
      return dateStr
    }
  }

  return (
    <div className="space-y-4">
      <h2 className="text-xl font-semibold mb-4 text-white">Activity Timeline</h2>
      {timeline.length === 0 ? (
        <div className="text-center py-12 text-white/40">No activity yet</div>
      ) : (
        <div className="space-y-3">
          {timeline.map((item, idx) => (
            <ActivityItem key={idx} item={item} showTimestamp />
          ))}
        </div>
      )}
    </div>
  )
}

function ActivityItem({ item, showTimestamp = false }: { item: any; showTimestamp?: boolean }) {
  const formatDate = (dateStr: string) => {
    if (!dateStr) return ''
    try {
      const date = new Date(dateStr)
      return date.toLocaleString()
    } catch {
      return dateStr
    }
  }

  const getIcon = () => {
    switch (item.type) {
      case 'feedback':
        return <MessageSquare className="w-4 h-4 text-purple-400" />
      case 'cluster':
        return <Zap className="w-4 h-4 text-blue-400" />
      case 'issue':
        return <AlertCircle className="w-4 h-4 text-yellow-400" />
      case 'pr':
        return <GitBranch className="w-4 h-4 text-green-400" />
      default:
        return <Activity className="w-4 h-4 text-white/40" />
    }
  }

  const getTitle = () => {
    switch (item.type) {
      case 'feedback':
        return `Feedback from @${item.data.author}`
      case 'cluster':
        return `Cluster: ${item.data.issue_title || 'Untitled'}`
      case 'issue':
        return `Issue #${item.data.number}: ${item.data.title}`
      case 'pr':
        return `PR #${item.data.number}: ${item.data.title}`
      default:
        return 'Activity'
    }
  }

  return (
    <div className="flex items-start gap-3 p-3 bg-white/5 border border-white/10 rounded-lg hover:bg-white/10 transition-colors">
      <div className="mt-0.5">{getIcon()}</div>
      <div className="flex-1">
        <div className="flex items-center justify-between">
          <div className="text-white font-medium">{getTitle()}</div>
          {showTimestamp && (
            <div className="text-xs text-white/40">{formatDate(item.timestamp)}</div>
          )}
        </div>
        {item.type === 'feedback' && (
          <div className="text-sm text-white/60 mt-1">{item.data.text}</div>
        )}
        {item.data.url && (
          <a
            href={item.data.url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-xs text-blue-400 hover:text-blue-300 mt-1 inline-flex items-center gap-1"
          >
            View <ExternalLink className="w-3 h-3" />
          </a>
        )}
      </div>
    </div>
  )
}

function IssuesTab({ issues }: { issues: any[] }) {
  return (
    <div className="space-y-4">
      <h2 className="text-xl font-semibold mb-4 text-white">Issues Created by Echo</h2>
      {issues.length === 0 ? (
        <div className="text-center py-12 text-white/40">No issues created yet</div>
      ) : (
        issues.map((issue) => (
          <div
            key={issue.id}
            className="bg-white/5 border border-white/10 rounded-lg p-4 hover:bg-white/10 transition-colors"
          >
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-2">
                  <AlertCircle className="w-5 h-5 text-yellow-400" />
                  <h3 className="font-semibold text-white">
                    #{issue.issue_number}: {issue.title}
                  </h3>
                </div>
                <p className="text-sm text-white/60 mb-3 line-clamp-2">{issue.body}</p>
                <div className="flex items-center gap-4 text-xs text-white/40">
                  <span>Status: {issue.status}</span>
                  {issue.created_at && (
                    <span>Created: {new Date(issue.created_at).toLocaleDateString()}</span>
                  )}
                </div>
              </div>
              {issue.issue_url && (
                <a
                  href={issue.issue_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="ml-4 p-2 hover:bg-white/10 rounded-lg transition-colors"
                >
                  <ExternalLink className="w-4 h-4 text-white/60" />
                </a>
              )}
            </div>
          </div>
        ))
      )}
    </div>
  )
}

function PRsTab({ prs }: { prs: any[] }) {
  return (
    <div className="space-y-4">
      <h2 className="text-xl font-semibold mb-4 text-white">Pull Requests Created by Echo</h2>
      {prs.length === 0 ? (
        <div className="text-center py-12 text-white/40">No pull requests created yet</div>
      ) : (
        prs.map((pr) => (
          <div
            key={pr.id}
            className="bg-white/5 border border-white/10 rounded-lg p-4 hover:bg-white/10 transition-colors"
          >
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-2">
                  <GitBranch className="w-5 h-5 text-green-400" />
                  <h3 className="font-semibold text-white">
                    #{pr.pr_number}: {pr.title}
                  </h3>
                </div>
                <p className="text-sm text-white/60 mb-3 line-clamp-2">{pr.description}</p>
                <div className="flex items-center gap-4 mb-3">
                  <div className="flex items-center gap-2 text-xs">
                    <span className="text-white/40">Confidence:</span>
                    <span className="text-white font-semibold">{Math.round(pr.confidence_score || 0)}%</span>
                  </div>
                  <div className="flex items-center gap-2 text-xs">
                    <CheckCircle className={`w-4 h-4 ${pr.tests_passing ? 'text-green-400' : 'text-white/20'}`} />
                    <span className="text-white/40">Tests</span>
                  </div>
                  <div className="flex items-center gap-2 text-xs">
                    <CheckCircle className={`w-4 h-4 ${pr.build_passing ? 'text-green-400' : 'text-white/20'}`} />
                    <span className="text-white/40">Build</span>
                  </div>
                  <div className="flex items-center gap-2 text-xs">
                    <CheckCircle className={`w-4 h-4 ${pr.lint_passing ? 'text-green-400' : 'text-white/20'}`} />
                    <span className="text-white/40">Lint</span>
                  </div>
                </div>
                <div className="flex items-center gap-4 text-xs text-white/40">
                  <span>Status: {pr.status}</span>
                  {pr.created_at && (
                    <span>Created: {new Date(pr.created_at).toLocaleDateString()}</span>
                  )}
                </div>
              </div>
              {pr.pr_url && (
                <a
                  href={pr.pr_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="ml-4 p-2 hover:bg-white/10 rounded-lg transition-colors"
                >
                  <ExternalLink className="w-4 h-4 text-white/60" />
                </a>
              )}
            </div>
          </div>
        ))
      )}
    </div>
  )
}

'use client'

import { useState, useEffect } from 'react'
import { Github, Twitter, Link as LinkIcon, CheckCircle, XCircle, Clock, Plus, Filter, MessageSquare, Activity, Zap, Settings, RefreshCw } from 'lucide-react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import AddFeedbackModal from '../components/AddFeedbackModal'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080/api/v1'

// Platform icons
const RedditIcon = () => (
  <svg className="w-4 h-4" viewBox="0 0 24 24" fill="currentColor">
    <path d="M12 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0zm5.01 4.744c.688 0 1.25.561 1.25 1.249a1.25 1.25 0 0 1-2.498.056l-2.597-.547-.8 3.747c1.824.07 3.48.632 4.674 1.488.308-.309.73-.491 1.207-.491.968 0 1.754.786 1.754 1.754 0 .716-.435 1.333-1.01 1.614a3.111 3.111 0 0 1 .042.52c0 2.694-3.13 4.87-7.004 4.87-3.874 0-7.004-2.176-7.004-4.87 0-.183.015-.366.043-.534A1.748 1.748 0 0 1 4.028 12c0-.968.786-1.754 1.754-1.754.463 0 .898.196 1.207.49 1.207-.883 2.878-1.43 4.744-1.487l.885-4.182a.342.342 0 0 1 .14-.197.35.35 0 0 1 .238-.042l2.906.617a1.214 1.214 0 0 1 1.108-.701zM9.25 12C8.561 12 8 12.562 8 13.25c0 .687.561 1.248 1.25 1.248.687 0 1.248-.561 1.248-1.249 0-.688-.561-1.249-1.249-1.249zm5.5 0c-.687 0-1.248.561-1.248 1.25 0 .687.561 1.248 1.249 1.248.688 0 1.249-.561 1.249-1.249 0-.687-.562-1.249-1.25-1.249zm-5.466 3.99a.327.327 0 0 0-.231.094.33.33 0 0 0 0 .463c.842.842 2.484.913 2.961.913.477 0 2.105-.056 2.961-.913a.361.361 0 0 0 .029-.463.33.33 0 0 0-.464 0c-.547.533-1.684.73-2.512.73-.828 0-1.979-.196-2.512-.73a.326.326 0 0 0-.232-.095z" />
  </svg>
)

const LinkedInIcon = () => (
  <svg className="w-4 h-4" viewBox="0 0 24 24" fill="currentColor">
    <path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z" />
  </svg>
)

export default function Dashboard() {
  const router = useRouter()
  const [activeTab, setActiveTab] = useState<'repos' | 'posts' | 'issues' | 'prs'>('repos')
  const [isAuthenticated, setIsAuthenticated] = useState(false)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    // Check if we're coming from a repository connection
    // If so, give a small delay before checking auth to allow backend to process
    const isFromConnection = sessionStorage.getItem('just_connected_repos') === 'true'
    if (isFromConnection) {
      sessionStorage.removeItem('just_connected_repos')
      // Small delay to ensure backend has processed
      setTimeout(() => {
        checkAuth()
      }, 1000)
    } else {
      checkAuth()
    }
  }, [])

  const checkAuth = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/github/repositories`, {
        credentials: 'include',
      })
      setIsAuthenticated(response.ok)
      // Only redirect on 401 (unauthorized), not on network errors
      if (response.status === 401) {
        router.push('/')
        return
      }
      // If response is not ok but not 401, log but don't redirect
      if (!response.ok) {
        console.error('Auth check failed:', response.status, response.statusText)
      }
    } catch (error) {
      // Network errors shouldn't redirect - user might just be offline
      console.error('Auth check error:', error)
      // Only redirect if we're sure it's an auth issue
      // For now, let the user stay on the page
    } finally {
      setIsLoading(false)
    }
  }

  if (isLoading) {
    return (
      <div className="min-h-screen bg-black text-white flex items-center justify-center">
        <div className="text-center">
          <div className="w-8 h-8 border-2 border-white/20 border-t-white rounded-full animate-spin mx-auto mb-4" />
          <p className="text-white/60">Loading...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-black text-white">
      {/* Header */}
      <header className="bg-white/5 backdrop-blur-sm border-b border-white/10">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <Link href="/" className="text-2xl font-bold text-white">
              Echo
            </Link>
            <nav className="flex gap-4">
              <button className="text-white/60 hover:text-white transition-colors">Settings</button>
              <button
                onClick={() => {
                  // Clear auth and redirect
                  document.cookie = 'github_token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT'
                  router.push('/')
                }}
                className="text-white/60 hover:text-white transition-colors"
              >
                Logout
              </button>
            </nav>
          </div>
        </div>
      </header>

      <div className="container mx-auto px-4 py-8">
        {/* Agent Pulse Section */}
        <div className="mb-8 p-6 bg-gradient-to-r from-zinc-900 to-black border border-white/10 rounded-2xl relative overflow-hidden group">
          <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity">
            <Zap className="w-16 h-16 text-white" />
          </div>
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-6 relative">
            <div className="flex items-center gap-4">
              <div className="relative">
                <div className="w-12 h-12 rounded-xl bg-white/5 border border-white/10 flex items-center justify-center">
                  <Activity className="w-6 h-6 text-blue-400" />
                </div>
                <div className="absolute -bottom-1 -right-1 w-4 h-4 bg-green-500 rounded-full border-2 border-black animate-pulse" />
              </div>
              <div>
                <h2 className="text-lg font-bold text-white flex items-center gap-2">
                  Echo Agent Pulse
                  <span className="text-[10px] bg-green-500/20 text-green-400 px-2 py-0.5 rounded-full uppercase tracking-widest font-bold">Active</span>
                </h2>
                <p className="text-sm text-white/50">Currently monitoring 4 community channels across 2 repositories.</p>
              </div>
            </div>
            <div className="flex items-center gap-8">
              <div className="text-right">
                <div className="text-[10px] uppercase font-bold text-white/30 tracking-widest mb-1">Status</div>
                <div className="text-sm font-medium text-white/90 italic">"Refining 'Export to PDF' issue synthesis..."</div>
              </div>
              <div className="h-10 w-[1px] bg-white/10 hidden md:block" />
              <button
                onClick={() => setActiveTab('posts')}
                className="px-4 py-2 bg-white/5 hover:bg-white/10 border border-white/10 rounded-lg text-xs font-bold transition-all"
              >
                View Live Feed
              </button>
            </div>
          </div>
        </div>

        {/* Tabs */}
        <div className="flex gap-4 mb-8 border-b border-white/10">
          <TabButton
            active={activeTab === 'repos'}
            onClick={() => setActiveTab('repos')}
            icon={<Github className="w-5 h-5" />}
            label="Repositories"
          />
          <TabButton
            active={activeTab === 'posts'}
            onClick={() => setActiveTab('posts')}
            icon={<Twitter className="w-5 h-5" />}
            label="Social Posts"
          />
          <TabButton
            active={activeTab === 'issues'}
            onClick={() => setActiveTab('issues')}
            icon={<LinkIcon className="w-5 h-5" />}
            label="Issues"
          />
          <TabButton
            active={activeTab === 'prs'}
            onClick={() => setActiveTab('prs')}
            icon={<CheckCircle className="w-5 h-5" />}
            label="Pull Requests"
          />
        </div>

        {/* Content */}
        <div className="bg-white/5 backdrop-blur-sm border border-white/10 rounded-lg p-6">
          {activeTab === 'repos' && <RepositoriesTab />}
          {activeTab === 'posts' && <PostsTab />}
          {activeTab === 'issues' && <IssuesTab />}
          {activeTab === 'prs' && <PRsTab />}
        </div>
      </div>
    </div>
  )
}

function TabButton({ active, onClick, icon, label }: { active: boolean, onClick: () => void, icon: React.ReactNode, label: string }) {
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

function RepositoriesTab() {
  const [repositories, setRepositories] = useState<any[]>([])
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    fetchRepositories()
  }, [])

  const fetchRepositories = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/repositories`, {
        credentials: 'include',
      })
      if (response.ok) {
        const data = await response.json()
        setRepositories(data.repositories || [])
      }
    } catch (error) {
      console.error('Error fetching repositories:', error)
    } finally {
      setIsLoading(false)
    }
  }

  const handleConnectRepo = () => {
    window.location.href = '/repos/select'
  }

  const formatDate = (dateStr: string | null) => {
    if (!dateStr) return 'Never'
    try {
      const date = new Date(dateStr)
      const now = new Date()
      const diffInHours = Math.floor((now.getTime() - date.getTime()) / (1000 * 60 * 60))
      if (diffInHours < 1) return 'Just now'
      if (diffInHours < 24) return `${diffInHours}h ago`
      const diffInDays = Math.floor(diffInHours / 24)
      if (diffInDays < 7) return `${diffInDays}d ago`
      return date.toLocaleDateString()
    } catch {
      return dateStr
    }
  }

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-2xl font-semibold text-white">Connected Repositories</h2>
        <button
          onClick={handleConnectRepo}
          className="flex items-center gap-2 bg-white text-black px-4 py-2 rounded-lg hover:bg-white/90 transition-colors font-semibold"
        >
          <Plus className="w-4 h-4" />
          Connect Repository
        </button>
      </div>

      {isLoading ? (
        <div className="text-center py-12">
          <div className="w-8 h-8 border-2 border-white/20 border-t-white rounded-full animate-spin mx-auto mb-4" />
          <p className="text-white/60">Loading repositories...</p>
        </div>
      ) : repositories.length === 0 ? (
        <div className="text-white/40">No repositories connected yet. Connect your first repository to get started.</div>
      ) : (
        <div className="space-y-3">
          {repositories.map((repo) => (
            <div
              key={repo.full_name}
              className="group border border-white/10 rounded-lg p-4 hover:bg-white/5 transition-colors relative"
            >
              <div className="flex items-center justify-between">
                <Link href={`/repos/${encodeURIComponent(repo.full_name)}`} className="flex items-center gap-3 flex-1">
                  <Github className="w-5 h-5 text-white/60 group-hover:text-white transition-colors" />
                  <div>
                    <h3 className="font-semibold text-white group-hover:text-blue-200 transition-colors">{repo.full_name}</h3>
                    <div className="flex items-center gap-4 mt-1 text-sm text-white/40">
                      <span>{repo.issues_count} issues</span>
                      <span>{repo.prs_count} PRs</span>
                      {repo.analyzed && <span className="text-green-400/80 font-medium">● Analyzed</span>}
                    </div>
                  </div>
                </Link>
                <div className="flex items-center gap-4 text-right">
                  <div className="text-sm text-white/40 hidden sm:block">
                    <div className="text-[10px] uppercase font-bold tracking-tighter">Last activity</div>
                    <div>{formatDate(repo.last_activity)}</div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      title="Force Sync"
                      className="p-2 rounded-lg bg-white/5 hover:bg-white/10 text-white/60 hover:text-white transition-all active:scale-95"
                    >
                      <RefreshCw className="w-4 h-4" />
                    </button>
                    <button
                      title="Repository Settings"
                      className="p-2 rounded-lg bg-white/5 hover:bg-white/10 text-white/60 hover:text-white transition-all active:scale-95"
                    >
                      <Settings className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

function PostsTab() {
  const [feedback, setFeedback] = useState<any[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [platformFilter, setPlatformFilter] = useState<string>('all')
  const [platforms, setPlatforms] = useState<any[]>([])

  useEffect(() => {
    fetchFeedback()
    fetchPlatforms()
  }, [])

  const fetchPlatforms = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/platforms/supported`, {
        credentials: 'include',
      })
      if (response.ok) {
        const data = await response.json()
        setPlatforms(data.platforms || [])
      }
    } catch (error) {
      console.error('Error fetching platforms:', error)
    }
  }

  const fetchFeedback = async () => {
    try {
      setIsLoading(true)
      const response = await fetch(`${API_BASE_URL}/social/feedback`, {
        credentials: 'include',
      })
      if (response.ok) {
        const data = await response.json()
        setFeedback(data.feedback || [])
      }
    } catch (error) {
      console.error('Error fetching feedback:', error)
    } finally {
      setIsLoading(false)
    }
  }

  const getPlatformIcon = (platform: string) => {
    switch (platform) {
      case 'reddit':
        return <span className="text-orange-400"><RedditIcon /></span>
      case 'linkedin':
        return <span className="text-blue-400"><LinkedInIcon /></span>
      case 'twitter':
        return <Twitter className="w-4 h-4 text-sky-400" />
      case 'manual':
        return <MessageSquare className="w-4 h-4 text-green-400" />
      default:
        return <MessageSquare className="w-4 h-4 text-white/40" />
    }
  }

  const filteredFeedback = platformFilter === 'all'
    ? feedback
    : feedback.filter(f => f.platform === platformFilter)

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <div className="flex items-center gap-4">
          <h2 className="text-2xl font-semibold text-white">Community Feedback</h2>
          <div className="flex items-center gap-2 bg-white/5 rounded-lg px-3 py-1.5">
            <Filter className="w-4 h-4 text-white/40" />
            <select
              value={platformFilter}
              onChange={(e) => setPlatformFilter(e.target.value)}
              className="bg-transparent text-white/80 text-sm focus:outline-none cursor-pointer"
            >
              <option value="all" className="bg-zinc-900">All Platforms</option>
              <option value="manual" className="bg-zinc-900">Manual</option>
              <option value="reddit" className="bg-zinc-900">Reddit</option>
              <option value="linkedin" className="bg-zinc-900">LinkedIn</option>
              <option value="twitter" className="bg-zinc-900">Twitter</option>
            </select>
          </div>
        </div>
        <button
          onClick={() => setIsModalOpen(true)}
          className="flex items-center gap-2 bg-white text-black px-4 py-2 rounded-lg hover:bg-white/90 transition-colors font-semibold"
        >
          <Plus className="w-4 h-4" />
          Add Feedback
        </button>
      </div>

      {/* Platform Status */}
      <div className="flex gap-2 mb-6 flex-wrap">
        {platforms.map(p => (
          <div
            key={p.id}
            className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-medium ${p.status === 'available' || p.auth_configured
              ? 'bg-green-500/10 text-green-400 border border-green-500/20'
              : 'bg-white/5 text-white/40 border border-white/10'
              }`}
          >
            {getPlatformIcon(p.id)}
            <span>{p.name}</span>
            {p.status === 'available' || p.auth_configured ? (
              <CheckCircle className="w-3 h-3" />
            ) : (
              <span className="text-[10px] opacity-60">Not configured</span>
            )}
          </div>
        ))}
      </div>

      {isLoading ? (
        <div className="text-center py-12">
          <div className="w-8 h-8 border-2 border-white/20 border-t-white rounded-full animate-spin mx-auto mb-4" />
          <p className="text-white/60">Loading feedback...</p>
        </div>
      ) : filteredFeedback.length === 0 ? (
        <div className="text-center py-12">
          <MessageSquare className="w-12 h-12 text-white/20 mx-auto mb-4" />
          <p className="text-white/40 mb-2">No feedback collected yet</p>
          <p className="text-white/30 text-sm">Click "Add Feedback" to import from Reddit, LinkedIn, or enter manually</p>
        </div>
      ) : (
        <div className="space-y-3">
          {filteredFeedback.map((f) => (
            <div
              key={f.id}
              className="border border-white/10 rounded-lg p-4 hover:bg-white/5 transition-colors"
            >
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-2">
                    {getPlatformIcon(f.platform)}
                    <span className="text-white/60 text-sm">@{f.author}</span>
                    {f.created_at && (
                      <span className="text-white/30 text-xs">
                        {new Date(f.created_at).toLocaleDateString()}
                      </span>
                    )}
                  </div>
                  <p className="text-white/90 line-clamp-3">{f.text}</p>
                </div>
                <div className="flex flex-col items-end gap-1 shrink-0">
                  <div className="flex items-center gap-1 text-sm">
                    <span className="text-white/40">Score:</span>
                    <span className="text-white font-medium">{Math.round(f.priority_score)}</span>
                  </div>
                  {f.likes > 0 && (
                    <div className="text-xs text-white/40">
                      {f.likes} likes
                    </div>
                  )}
                  <div className={`text-xs px-2 py-0.5 rounded-full ${f.status === 'pending' ? 'bg-yellow-500/10 text-yellow-400' :
                    f.status === 'processed' ? 'bg-green-500/10 text-green-400' :
                      'bg-white/5 text-white/40'
                    }`}>
                    {f.status}
                  </div>
                  {/* Sentiment Indicator */}
                  <div className="flex items-center gap-1.5 mt-2">
                    <div className={`w-2 h-2 rounded-full ${(f.sentiment === 'positive' || f.priority_score > 20) ? 'bg-green-500 shadow-[0_0_8px_rgba(34,197,94,0.5)]' :
                      (f.sentiment === 'negative' || f.priority_score < 5) ? 'bg-red-500 shadow-[0_0_8px_rgba(239,68,68,0.5)]' :
                        'bg-blue-400 shadow-[0_0_8px_rgba(96,165,250,0.5)]'
                      }`} />
                    <span className="text-[10px] uppercase font-bold text-white/40 tracking-wider">
                      {(f.sentiment || (f.priority_score > 20 ? 'positive' : f.priority_score < 5 ? 'negative' : 'neutral'))}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      <AddFeedbackModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        onSuccess={fetchFeedback}
      />
    </div>
  )
}

function IssuesTab() {
  const [issues, setIssues] = useState<any[]>([])
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    fetchIssues()
  }, [])

  const fetchIssues = async () => {
    try {
      setIsLoading(true)
      const response = await fetch(`${API_BASE_URL}/issues`, {
        credentials: 'include',
      })
      if (response.ok) {
        const data = await response.json()
        setIssues(data.issues || [])
      }
    } catch (error) {
      console.error('Error fetching issues:', error)
    } finally {
      setIsLoading(false)
    }
  }

  const getStatusDisplay = (status: string) => {
    const statusMap: Record<string, { label: string, key: string }> = {
      'draft': { label: 'Draft', key: 'awaiting_approval' },
      'created': { label: 'Created', key: 'approved' },
      'closed': { label: 'Closed', key: 'rejected' },
    }
    return statusMap[status] || { label: status, key: status }
  }

  if (isLoading) {
    return (
      <div>
        <h2 className="text-2xl font-semibold mb-6 text-white">Synthesized Issues</h2>
        <div className="text-center py-12">
          <div className="w-8 h-8 border-2 border-white/20 border-t-white rounded-full animate-spin mx-auto mb-4" />
          <p className="text-white/60">Loading issues...</p>
        </div>
      </div>
    )
  }

  return (
    <div>
      <h2 className="text-2xl font-semibold mb-6 text-white">Synthesized Issues</h2>
      {issues.length === 0 ? (
        <div className="text-white/40">No issues created by Echo yet.</div>
      ) : (
        <div className="space-y-4">
          {issues.map((issue) => {
            const statusDisplay = getStatusDisplay(issue.status)
            return (
              <IssueCard
                key={issue.id}
                title={issue.title}
                status={statusDisplay.key}
                clusterId={issue.cluster_id || 'N/A'}
                issueUrl={issue.issue_url}
                issueNumber={issue.issue_number}
                repoFullName={issue.repo_full_name}
              />
            )
          })}
        </div>
      )}
    </div>
  )
}

function PRsTab() {
  const [prs, setPRs] = useState<any[]>([])
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    fetchPRs()
  }, [])

  const fetchPRs = async () => {
    try {
      setIsLoading(true)
      const response = await fetch(`${API_BASE_URL}/pull-requests`, {
        credentials: 'include',
      })
      if (response.ok) {
        const data = await response.json()
        setPRs(data.pull_requests || [])
      }
    } catch (error) {
      console.error('Error fetching pull requests:', error)
    } finally {
      setIsLoading(false)
    }
  }

  if (isLoading) {
    return (
      <div>
        <h2 className="text-2xl font-semibold mb-6 text-white">Generated Pull Requests</h2>
        <div className="text-center py-12">
          <div className="w-8 h-8 border-2 border-white/20 border-t-white rounded-full animate-spin mx-auto mb-4" />
          <p className="text-white/60">Loading pull requests...</p>
        </div>
      </div>
    )
  }

  return (
    <div>
      <h2 className="text-2xl font-semibold mb-6 text-white">Generated Pull Requests</h2>
      {prs.length === 0 ? (
        <div className="text-white/40">No pull requests created by Echo yet.</div>
      ) : (
        <div className="space-y-4">
          {prs.map((pr) => (
            <PRCard
              key={pr.id}
              title={pr.title}
              status={pr.status}
              confidence={pr.confidence_score || 0}
              prUrl={pr.pr_url}
              prNumber={pr.pr_number}
              repoFullName={pr.repo_full_name}
              testsPassing={pr.tests_passing}
              buildPassing={pr.build_passing}
              lintPassing={pr.lint_passing}
            />
          ))}
        </div>
      )}
    </div>
  )
}

function IssueCard({
  title,
  status,
  clusterId,
  issueUrl,
  issueNumber,
  repoFullName
}: {
  title: string,
  status: string,
  clusterId: string,
  issueUrl?: string,
  issueNumber?: number,
  repoFullName?: string
}) {
  const statusConfig = {
    awaiting_approval: { icon: <Clock className="w-4 h-4" />, color: 'text-yellow-400', bg: 'bg-yellow-500/10 border-yellow-500/20' },
    approved: { icon: <CheckCircle className="w-4 h-4" />, color: 'text-green-400', bg: 'bg-green-500/10 border-green-500/20' },
    rejected: { icon: <XCircle className="w-4 h-4" />, color: 'text-red-400', bg: 'bg-red-500/10 border-red-500/20' },
  }

  const config = statusConfig[status as keyof typeof statusConfig] || statusConfig.awaiting_approval

  return (
    <div className="border border-white/10 rounded-lg p-4 hover:bg-white/5 transition-colors">
      <div className="flex justify-between items-start">
        <div>
          <h3 className="font-semibold text-lg mb-2 text-white">
            {issueUrl ? (
              <a href={issueUrl} target="_blank" rel="noopener noreferrer" className="hover:text-blue-400 transition-colors">
                {title}
              </a>
            ) : (
              title
            )}
          </h3>
          <div className="flex items-center gap-3 text-sm text-white/40">
            {repoFullName && <span>{repoFullName}</span>}
            {issueNumber && <span>#{issueNumber}</span>}
            <span>Cluster: {clusterId}</span>
          </div>
        </div>
        <div className={`flex items-center gap-2 px-3 py-1 rounded-full border ${config.bg} ${config.color}`}>
          {config.icon}
          <span className="text-sm capitalize">{status.replace('_', ' ')}</span>
        </div>
      </div>
      <div className="mt-4 flex gap-2">
        <button className="text-white/80 hover:text-white text-sm font-medium">
          View Details
        </button>
        {status === 'awaiting_approval' && (
          <>
            <button className="text-green-400 hover:text-green-300 text-sm font-medium">
              Approve
            </button>
            <button className="text-red-400 hover:text-red-300 text-sm font-medium">
              Reject
            </button>
          </>
        )}
      </div>
    </div>
  )
}

function PRCard({
  title,
  status,
  confidence,
  prUrl,
  prNumber,
  repoFullName,
  testsPassing,
  buildPassing,
  lintPassing
}: {
  title: string,
  status: string,
  confidence: number,
  prUrl: string,
  prNumber?: number,
  repoFullName?: string,
  testsPassing?: boolean,
  buildPassing?: boolean,
  lintPassing?: boolean
}) {
  return (
    <div className="border border-white/10 rounded-lg p-4 hover:bg-white/5 transition-colors">
      <div className="flex justify-between items-start">
        <div>
          <h3 className="font-semibold text-lg mb-2 text-white">
            <a href={prUrl} target="_blank" rel="noopener noreferrer" className="hover:text-blue-400 transition-colors">
              {title}
            </a>
          </h3>
          <div className="flex items-center gap-3 text-sm text-white/60">
            {repoFullName && <span>{repoFullName}</span>}
            {prNumber && <span>#{prNumber}</span>}
            <a href={prUrl} target="_blank" rel="noopener noreferrer" className="hover:text-white transition-colors">
              View on GitHub →
            </a>
          </div>
        </div>
        <div className="text-right">
          <div className="text-sm text-white/40 mb-1">Confidence</div>
          <div className="text-2xl font-bold text-white">{confidence}%</div>
        </div>
      </div>
      <div className="mt-4 flex gap-4 text-sm text-white/60">
        <div className="flex items-center gap-2">
          {testsPassing ? (
            <CheckCircle className="w-4 h-4 text-green-400" />
          ) : (
            <XCircle className="w-4 h-4 text-red-400" />
          )}
          <span>Tests {testsPassing ? 'Passing' : 'Failing'}</span>
        </div>
        <div className="flex items-center gap-2">
          {buildPassing ? (
            <CheckCircle className="w-4 h-4 text-green-400" />
          ) : (
            <XCircle className="w-4 h-4 text-red-400" />
          )}
          <span>Build {buildPassing ? 'Passing' : 'Failing'}</span>
        </div>
        <div className="flex items-center gap-2">
          {lintPassing ? (
            <CheckCircle className="w-4 h-4 text-green-400" />
          ) : (
            <XCircle className="w-4 h-4 text-red-400" />
          )}
          <span>Lint {lintPassing ? 'Passing' : 'Failing'}</span>
        </div>
      </div>
    </div>
  )
}


'use client'

import { useState, useEffect } from 'react'
import { Github, Twitter, Link as LinkIcon, CheckCircle, XCircle, Clock, Plus } from 'lucide-react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080/api/v1'

export default function Dashboard() {
  const router = useRouter()
  const [activeTab, setActiveTab] = useState<'repos' | 'posts' | 'issues' | 'prs'>('repos')
  const [isAuthenticated, setIsAuthenticated] = useState(false)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    checkAuth()
  }, [])

  const checkAuth = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/github/repositories`, {
        credentials: 'include',
      })
      setIsAuthenticated(response.ok)
      if (!response.ok && response.status === 401) {
        router.push('/')
      }
    } catch (error) {
      router.push('/')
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
      className={`flex items-center gap-2 px-4 py-2 border-b-2 transition-colors ${
        active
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
            <Link
              key={repo.full_name}
              href={`/repos/${encodeURIComponent(repo.full_name)}`}
              className="block border border-white/10 rounded-lg p-4 hover:bg-white/5 transition-colors"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Github className="w-5 h-5 text-white/60" />
                  <div>
                    <h3 className="font-semibold text-white">{repo.full_name}</h3>
                    <div className="flex items-center gap-4 mt-1 text-sm text-white/40">
                      <span>{repo.issues_count} issues</span>
                      <span>{repo.prs_count} PRs</span>
                      {repo.analyzed && <span className="text-green-400">Analyzed</span>}
                    </div>
                  </div>
                </div>
                <div className="text-right text-sm text-white/40">
                  <div>Last activity</div>
                  <div>{formatDate(repo.last_activity)}</div>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}

function PostsTab() {
  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-2xl font-semibold text-white">Monitored Social Posts</h2>
        <button className="flex items-center gap-2 bg-white text-black px-4 py-2 rounded-lg hover:bg-white/90 transition-colors font-semibold">
          <Plus className="w-4 h-4" />
          Add Post
        </button>
      </div>
      <div className="text-white/40">No posts being monitored yet. Add a post to start collecting feedback.</div>
    </div>
  )
}

function IssuesTab() {
  return (
    <div>
      <h2 className="text-2xl font-semibold mb-6 text-white">Synthesized Issues</h2>
      <div className="space-y-4">
        <IssueCard
          title="User feedback: Dark mode toggle not working"
          status="awaiting_approval"
          clusterId="abc123"
        />
        <IssueCard
          title="Feature request: Add keyboard shortcuts"
          status="approved"
          clusterId="def456"
        />
      </div>
    </div>
  )
}

function PRsTab() {
  return (
    <div>
      <h2 className="text-2xl font-semibold mb-6 text-white">Generated Pull Requests</h2>
      <div className="space-y-4">
        <PRCard
          title="Fix: Dark mode toggle not working"
          status="pr_created"
          confidence={85}
          prUrl="https://github.com/owner/repo/pull/123"
        />
      </div>
    </div>
  )
}

function IssueCard({ title, status, clusterId }: { title: string, status: string, clusterId: string }) {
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
          <h3 className="font-semibold text-lg mb-2 text-white">{title}</h3>
          <p className="text-sm text-white/40">Cluster ID: {clusterId}</p>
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

function PRCard({ title, status, confidence, prUrl }: { title: string, status: string, confidence: number, prUrl: string }) {
  return (
    <div className="border border-white/10 rounded-lg p-4 hover:bg-white/5 transition-colors">
      <div className="flex justify-between items-start">
        <div>
          <h3 className="font-semibold text-lg mb-2 text-white">{title}</h3>
          <a href={prUrl} target="_blank" rel="noopener noreferrer" className="text-sm text-white/60 hover:text-white transition-colors">
            View on GitHub →
          </a>
        </div>
        <div className="text-right">
          <div className="text-sm text-white/40 mb-1">Confidence</div>
          <div className="text-2xl font-bold text-white">{confidence}%</div>
        </div>
      </div>
      <div className="mt-4 flex gap-4 text-sm text-white/60">
        <div className="flex items-center gap-2">
          <CheckCircle className="w-4 h-4 text-green-400" />
          <span>Tests Passing</span>
        </div>
        <div className="flex items-center gap-2">
          <CheckCircle className="w-4 h-4 text-green-400" />
          <span>Build Passing</span>
        </div>
        <div className="flex items-center gap-2">
          <CheckCircle className="w-4 h-4 text-green-400" />
          <span>Lint Passing</span>
        </div>
      </div>
    </div>
  )
}


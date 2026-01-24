'use client'

import { useState } from 'react'
import { X, MessageSquare, Link as LinkIcon, FileText, Loader2 } from 'lucide-react'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080/api/v1'

// Platform icons as SVG components
const RedditIcon = () => (
    <svg className="w-5 h-5" viewBox="0 0 24 24" fill="currentColor">
        <path d="M12 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0zm5.01 4.744c.688 0 1.25.561 1.25 1.249a1.25 1.25 0 0 1-2.498.056l-2.597-.547-.8 3.747c1.824.07 3.48.632 4.674 1.488.308-.309.73-.491 1.207-.491.968 0 1.754.786 1.754 1.754 0 .716-.435 1.333-1.01 1.614a3.111 3.111 0 0 1 .042.52c0 2.694-3.13 4.87-7.004 4.87-3.874 0-7.004-2.176-7.004-4.87 0-.183.015-.366.043-.534A1.748 1.748 0 0 1 4.028 12c0-.968.786-1.754 1.754-1.754.463 0 .898.196 1.207.49 1.207-.883 2.878-1.43 4.744-1.487l.885-4.182a.342.342 0 0 1 .14-.197.35.35 0 0 1 .238-.042l2.906.617a1.214 1.214 0 0 1 1.108-.701zM9.25 12C8.561 12 8 12.562 8 13.25c0 .687.561 1.248 1.25 1.248.687 0 1.248-.561 1.248-1.249 0-.688-.561-1.249-1.249-1.249zm5.5 0c-.687 0-1.248.561-1.248 1.25 0 .687.561 1.248 1.249 1.248.688 0 1.249-.561 1.249-1.249 0-.687-.562-1.249-1.25-1.249zm-5.466 3.99a.327.327 0 0 0-.231.094.33.33 0 0 0 0 .463c.842.842 2.484.913 2.961.913.477 0 2.105-.056 2.961-.913a.361.361 0 0 0 .029-.463.33.33 0 0 0-.464 0c-.547.533-1.684.73-2.512.73-.828 0-1.979-.196-2.512-.73a.326.326 0 0 0-.232-.095z" />
    </svg>
)

const LinkedInIcon = () => (
    <svg className="w-5 h-5" viewBox="0 0 24 24" fill="currentColor">
        <path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z" />
    </svg>
)

interface AddFeedbackModalProps {
    isOpen: boolean
    onClose: () => void
    repoFullName?: string
    onSuccess?: () => void
}

type TabType = 'manual' | 'reddit' | 'linkedin'

export default function AddFeedbackModal({
    isOpen,
    onClose,
    repoFullName = '',
    onSuccess
}: AddFeedbackModalProps) {
    const [activeTab, setActiveTab] = useState<TabType>('manual')
    const [isLoading, setIsLoading] = useState(false)
    const [error, setError] = useState<string | null>(null)
    const [success, setSuccess] = useState<string | null>(null)

    // Manual input state
    const [manualText, setManualText] = useState('')
    const [manualAuthor, setManualAuthor] = useState('')
    const [manualSource, setManualSource] = useState('')

    // Reddit state
    const [redditUrl, setRedditUrl] = useState('')
    const [redditLimit, setRedditLimit] = useState(50)

    // LinkedIn state
    const [linkedinUrl, setLinkedInUrl] = useState('')

    // Selected repo
    const [selectedRepo, setSelectedRepo] = useState(repoFullName)

    if (!isOpen) return null

    const resetForm = () => {
        setManualText('')
        setManualAuthor('')
        setManualSource('')
        setRedditUrl('')
        setLinkedInUrl('')
        setError(null)
        setSuccess(null)
    }

    const handleClose = () => {
        resetForm()
        onClose()
    }

    const handleSubmitManual = async () => {
        if (!manualText.trim()) {
            setError('Please enter feedback text')
            return
        }
        if (!selectedRepo) {
            setError('Please select a repository')
            return
        }

        setIsLoading(true)
        setError(null)

        try {
            const response = await fetch(`${API_BASE_URL}/platforms/manual/submit`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                credentials: 'include',
                body: JSON.stringify({
                    text: manualText,
                    repo_full_name: selectedRepo,
                    author: manualAuthor || undefined,
                    source: manualSource || undefined,
                }),
            })

            if (!response.ok) {
                const data = await response.json()
                throw new Error(data.detail || 'Failed to submit feedback')
            }

            setSuccess('Feedback submitted successfully!')
            setTimeout(() => {
                handleClose()
                onSuccess?.()
            }, 1500)
        } catch (err) {
            setError(err instanceof Error ? err.message : 'Failed to submit feedback')
        } finally {
            setIsLoading(false)
        }
    }

    const handleSubmitReddit = async () => {
        if (!redditUrl.trim()) {
            setError('Please enter a Reddit post URL')
            return
        }
        if (!selectedRepo) {
            setError('Please select a repository')
            return
        }

        setIsLoading(true)
        setError(null)

        try {
            const response = await fetch(`${API_BASE_URL}/platforms/reddit/monitor`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                credentials: 'include',
                body: JSON.stringify({
                    post_url: redditUrl,
                    repo_full_name: selectedRepo,
                    limit: redditLimit,
                    min_score: 1,
                }),
            })

            const data = await response.json()

            if (!response.ok) {
                throw new Error(data.detail || 'Failed to monitor Reddit post')
            }

            setSuccess(`Successfully ingested ${data.comments_ingested} comments!`)
            setTimeout(() => {
                handleClose()
                onSuccess?.()
            }, 1500)
        } catch (err) {
            setError(err instanceof Error ? err.message : 'Failed to monitor Reddit post')
        } finally {
            setIsLoading(false)
        }
    }

    const handleSubmitLinkedIn = async () => {
        if (!linkedinUrl.trim()) {
            setError('Please enter a LinkedIn post URL')
            return
        }
        if (!selectedRepo) {
            setError('Please select a repository')
            return
        }

        setIsLoading(true)
        setError(null)

        try {
            const response = await fetch(`${API_BASE_URL}/platforms/linkedin/monitor`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                credentials: 'include',
                body: JSON.stringify({
                    post_url: linkedinUrl,
                    repo_full_name: selectedRepo,
                    limit: 50,
                    use_selenium: true,
                }),
            })

            const data = await response.json()

            if (!response.ok) {
                throw new Error(data.detail || 'Failed to monitor LinkedIn post')
            }

            if (data.status === 'warning') {
                setError(data.message)
            } else {
                setSuccess(`Successfully ingested ${data.comments_ingested} comments!`)
                setTimeout(() => {
                    handleClose()
                    onSuccess?.()
                }, 1500)
            }
        } catch (err) {
            setError(err instanceof Error ? err.message : 'Failed to monitor LinkedIn post')
        } finally {
            setIsLoading(false)
        }
    }

    return (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50">
            <div className="bg-zinc-900 border border-white/10 rounded-xl w-full max-w-lg mx-4 overflow-hidden">
                {/* Header */}
                <div className="flex items-center justify-between px-6 py-4 border-b border-white/10">
                    <h2 className="text-xl font-semibold text-white">Add Feedback</h2>
                    <button
                        onClick={handleClose}
                        className="text-white/60 hover:text-white transition-colors"
                    >
                        <X className="w-5 h-5" />
                    </button>
                </div>

                {/* Tabs */}
                <div className="flex border-b border-white/10">
                    <button
                        onClick={() => setActiveTab('manual')}
                        className={`flex-1 flex items-center justify-center gap-2 px-4 py-3 text-sm font-medium transition-colors ${activeTab === 'manual'
                                ? 'text-white border-b-2 border-white bg-white/5'
                                : 'text-white/60 hover:text-white'
                            }`}
                    >
                        <FileText className="w-4 h-4" />
                        Manual
                    </button>
                    <button
                        onClick={() => setActiveTab('reddit')}
                        className={`flex-1 flex items-center justify-center gap-2 px-4 py-3 text-sm font-medium transition-colors ${activeTab === 'reddit'
                                ? 'text-orange-400 border-b-2 border-orange-400 bg-orange-500/5'
                                : 'text-white/60 hover:text-white'
                            }`}
                    >
                        <RedditIcon />
                        Reddit
                    </button>
                    <button
                        onClick={() => setActiveTab('linkedin')}
                        className={`flex-1 flex items-center justify-center gap-2 px-4 py-3 text-sm font-medium transition-colors ${activeTab === 'linkedin'
                                ? 'text-blue-400 border-b-2 border-blue-400 bg-blue-500/5'
                                : 'text-white/60 hover:text-white'
                            }`}
                    >
                        <LinkedInIcon />
                        LinkedIn
                    </button>
                </div>

                {/* Content */}
                <div className="p-6 space-y-4">
                    {/* Repository selector (common) */}
                    <div>
                        <label className="block text-sm font-medium text-white/80 mb-2">
                            Repository
                        </label>
                        <input
                            type="text"
                            value={selectedRepo}
                            onChange={(e) => setSelectedRepo(e.target.value)}
                            placeholder="owner/repo"
                            className="w-full bg-black/50 border border-white/20 rounded-lg px-4 py-2.5 text-white placeholder-white/40 focus:border-white/40 focus:outline-none transition-colors"
                        />
                    </div>

                    {/* Manual Tab */}
                    {activeTab === 'manual' && (
                        <>
                            <div>
                                <label className="block text-sm font-medium text-white/80 mb-2">
                                    Feedback Text *
                                </label>
                                <textarea
                                    value={manualText}
                                    onChange={(e) => setManualText(e.target.value)}
                                    placeholder="Enter the user feedback here..."
                                    rows={4}
                                    className="w-full bg-black/50 border border-white/20 rounded-lg px-4 py-2.5 text-white placeholder-white/40 focus:border-white/40 focus:outline-none transition-colors resize-none"
                                />
                            </div>
                            <div className="grid grid-cols-2 gap-4">
                                <div>
                                    <label className="block text-sm font-medium text-white/80 mb-2">
                                        Author (optional)
                                    </label>
                                    <input
                                        type="text"
                                        value={manualAuthor}
                                        onChange={(e) => setManualAuthor(e.target.value)}
                                        placeholder="User name"
                                        className="w-full bg-black/50 border border-white/20 rounded-lg px-4 py-2.5 text-white placeholder-white/40 focus:border-white/40 focus:outline-none transition-colors"
                                    />
                                </div>
                                <div>
                                    <label className="block text-sm font-medium text-white/80 mb-2">
                                        Source (optional)
                                    </label>
                                    <input
                                        type="text"
                                        value={manualSource}
                                        onChange={(e) => setManualSource(e.target.value)}
                                        placeholder="e.g., email, discord"
                                        className="w-full bg-black/50 border border-white/20 rounded-lg px-4 py-2.5 text-white placeholder-white/40 focus:border-white/40 focus:outline-none transition-colors"
                                    />
                                </div>
                            </div>
                        </>
                    )}

                    {/* Reddit Tab */}
                    {activeTab === 'reddit' && (
                        <>
                            <div>
                                <label className="block text-sm font-medium text-white/80 mb-2">
                                    Reddit Post URL *
                                </label>
                                <input
                                    type="text"
                                    value={redditUrl}
                                    onChange={(e) => setRedditUrl(e.target.value)}
                                    placeholder="https://www.reddit.com/r/programming/comments/..."
                                    className="w-full bg-black/50 border border-white/20 rounded-lg px-4 py-2.5 text-white placeholder-white/40 focus:border-white/40 focus:outline-none transition-colors"
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-white/80 mb-2">
                                    Max Comments: {redditLimit}
                                </label>
                                <input
                                    type="range"
                                    min={10}
                                    max={200}
                                    value={redditLimit}
                                    onChange={(e) => setRedditLimit(parseInt(e.target.value))}
                                    className="w-full accent-orange-500"
                                />
                            </div>
                            <div className="bg-orange-500/10 border border-orange-500/20 rounded-lg p-3 text-sm text-orange-300">
                                <strong>Note:</strong> Requires Reddit API credentials in backend .env file
                            </div>
                        </>
                    )}

                    {/* LinkedIn Tab */}
                    {activeTab === 'linkedin' && (
                        <>
                            <div>
                                <label className="block text-sm font-medium text-white/80 mb-2">
                                    LinkedIn Post URL *
                                </label>
                                <input
                                    type="text"
                                    value={linkedinUrl}
                                    onChange={(e) => setLinkedInUrl(e.target.value)}
                                    placeholder="https://www.linkedin.com/posts/..."
                                    className="w-full bg-black/50 border border-white/20 rounded-lg px-4 py-2.5 text-white placeholder-white/40 focus:border-white/40 focus:outline-none transition-colors"
                                />
                            </div>
                            <div className="bg-blue-500/10 border border-blue-500/20 rounded-lg p-3 text-sm text-blue-300">
                                <strong>Note:</strong> LinkedIn scraping may be limited. If no comments are found, try the Manual input tab instead.
                            </div>
                        </>
                    )}

                    {/* Error/Success Messages */}
                    {error && (
                        <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-3 text-sm text-red-400">
                            {error}
                        </div>
                    )}
                    {success && (
                        <div className="bg-green-500/10 border border-green-500/30 rounded-lg p-3 text-sm text-green-400">
                            {success}
                        </div>
                    )}
                </div>

                {/* Footer */}
                <div className="flex justify-end gap-3 px-6 py-4 border-t border-white/10 bg-black/30">
                    <button
                        onClick={handleClose}
                        className="px-4 py-2 text-white/60 hover:text-white transition-colors"
                    >
                        Cancel
                    </button>
                    <button
                        onClick={() => {
                            if (activeTab === 'manual') handleSubmitManual()
                            else if (activeTab === 'reddit') handleSubmitReddit()
                            else if (activeTab === 'linkedin') handleSubmitLinkedIn()
                        }}
                        disabled={isLoading}
                        className="flex items-center gap-2 bg-white text-black px-5 py-2 rounded-lg font-semibold hover:bg-white/90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                        {isLoading && <Loader2 className="w-4 h-4 animate-spin" />}
                        {activeTab === 'manual' && 'Submit Feedback'}
                        {activeTab === 'reddit' && 'Monitor Post'}
                        {activeTab === 'linkedin' && 'Scrape Comments'}
                    </button>
                </div>
            </div>
        </div>
    )
}

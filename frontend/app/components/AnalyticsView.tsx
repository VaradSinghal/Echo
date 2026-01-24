'use client'

import React from 'react'
import { TrendingUp, MessageSquare, Zap, BarChart3, PieChart } from 'lucide-react'

interface AnalyticsViewProps {
    repoFullName: string
    statistics: {
        total_issues: number
        total_prs: number
        total_clusters: number
        total_feedback: number
    }
    feedback: any[]
}

export default function AnalyticsView({ repoFullName, statistics, feedback }: AnalyticsViewProps) {
    // Mock data for sentiment if not present
    const sentimentStats = {
        positive: 65,
        neutral: 25,
        negative: 10
    }

    // Generate engagement trend mock data
    const engagementTrend = [45, 52, 38, 65, 48, 72, 58]

    return (
        <div className="space-y-8 animate-in fade-in duration-500">
            <div className="flex items-center justify-between">
                <h2 className="text-2xl font-bold text-white">Insights & Analytics</h2>
                <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-white/5 border border-white/10 text-xs text-white/60">
                    <Clock className="w-3 h-3" />
                    <span>Last 7 Days</span>
                </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Sentiment Analysis Card */}
                <div className="bg-white/[0.03] border border-white/10 rounded-2xl p-6 hover:border-white/20 transition-all">
                    <div className="flex items-center gap-2 mb-6">
                        <PieChart className="w-5 h-5 text-blue-400" />
                        <h3 className="font-semibold text-white">Sentiment Overview</h3>
                    </div>

                    <div className="flex items-center gap-8">
                        <div className="relative w-32 h-32">
                            <svg className="w-full h-full" viewBox="0 0 36 36">
                                <circle cx="18" cy="18" r="15.5" fill="none" className="stroke-white/10" strokeWidth="3" />
                                <circle
                                    cx="18" cy="18" r="15.5" fill="none"
                                    className="stroke-green-500"
                                    strokeWidth="3"
                                    strokeDasharray={`${sentimentStats.positive} 100`}
                                    strokeDashoffset="25"
                                    strokeLinecap="round"
                                />
                                <circle
                                    cx="18" cy="18" r="15.5" fill="none"
                                    className="stroke-blue-400"
                                    strokeWidth="3"
                                    strokeDasharray={`${sentimentStats.neutral} 100`}
                                    strokeDashoffset={25 - sentimentStats.positive}
                                    strokeLinecap="round"
                                />
                            </svg>
                            <div className="absolute inset-0 flex flex-col items-center justify-center">
                                <span className="text-2xl font-bold text-white">{sentimentStats.positive}%</span>
                                <span className="text-[10px] text-white/40 uppercase">Positive</span>
                            </div>
                        </div>

                        <div className="flex-1 space-y-3">
                            <SentimentBar label="Positive" percentage={sentimentStats.positive} color="bg-green-500" />
                            <SentimentBar label="Neutral" percentage={sentimentStats.neutral} color="bg-blue-400" />
                            <SentimentBar label="Negative" percentage={sentimentStats.negative} color="bg-red-500" />
                        </div>
                    </div>
                </div>

                {/* Engagement Trend Card */}
                <div className="bg-white/[0.03] border border-white/10 rounded-2xl p-6 hover:border-white/20 transition-all">
                    <div className="flex items-center gap-2 mb-6">
                        <TrendingUp className="w-5 h-5 text-purple-400" />
                        <h3 className="font-semibold text-white">Engagement Velocity</h3>
                    </div>

                    <div className="h-32 flex items-end gap-2 px-2">
                        {engagementTrend.map((value, i) => (
                            <div
                                key={i}
                                className="flex-1 bg-white/10 hover:bg-white/30 rounded-t-sm transition-all group relative"
                                style={{ height: `${value}%` }}
                            >
                                <div className="absolute -top-8 left-1/2 -translate-x-1/2 bg-white text-black text-[10px] font-bold px-1.5 py-0.5 rounded opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap">
                                    {value} interactions
                                </div>
                            </div>
                        ))}
                    </div>
                    <div className="flex justify-between mt-4 text-[10px] text-white/30 uppercase font-bold tracking-widest px-1">
                        <span>Mon</span>
                        <span>Tue</span>
                        <span>Wed</span>
                        <span>Thu</span>
                        <span>Fri</span>
                        <span>Sat</span>
                        <span>Sun</span>
                    </div>
                </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <MetricCard
                    icon={<MessageSquare className="w-4 h-4" />}
                    label="Total Insights"
                    value={statistics.total_feedback}
                    trend="+12%"
                />
                <MetricCard
                    icon={<Zap className="w-4 h-4" />}
                    label="Cluster Density"
                    value={(statistics.total_feedback / (statistics.total_clusters || 1)).toFixed(1)}
                    trend="Stable"
                />
                <MetricCard
                    icon={<BarChart3 className="w-4 h-4" />}
                    label="PR Approval Rate"
                    value="94%"
                    trend="+2.4%"
                />
            </div>

            {/* Strategic Summary */}
            <div className="bg-gradient-to-br from-blue-500/10 to-purple-500/10 border border-white/10 rounded-2xl p-8 overflow-hidden relative group">
                <div className="absolute top-0 right-0 p-8 opacity-10 group-hover:opacity-20 transition-opacity">
                    <Zap className="w-32 h-32 text-white" />
                </div>
                <div className="relative">
                    <h3 className="text-xl font-bold text-white mb-2">Agent Recommendation</h3>
                    <p className="max-w-2xl text-white/70 leading-relaxed">
                        Based on the high volume of negative sentiment around the current dashboard loading states,
                        I recommend prioritizing the <strong>Optimistic UI Update</strong> cluster.
                        Engagement for this topic has increased by 45% in the last 48 hours.
                    </p>
                    <button className="mt-6 px-6 py-2.5 bg-white text-black rounded-xl font-bold text-sm hover:scale-105 transition-transform active:scale-95">
                        Optimize Now
                    </button>
                </div>
            </div>
        </div>
    )
}

function SentimentBar({ label, percentage, color }: { label: string, percentage: number, color: string }) {
    return (
        <div className="space-y-1">
            <div className="flex justify-between text-[11px] font-medium uppercase tracking-wider text-white/40">
                <span>{label}</span>
                <span>{percentage}%</span>
            </div>
            <div className="h-1.5 w-full bg-white/5 rounded-full overflow-hidden">
                <div className={`h-full ${color} rounded-full`} style={{ width: `${percentage}%` }} />
            </div>
        </div>
    )
}

function MetricCard({ icon, label, value, trend }: { icon: React.ReactNode, label: string, value: string | number, trend: string }) {
    return (
        <div className="bg-white/[0.02] border border-white/5 rounded-2xl p-5 hover:bg-white/[0.04] transition-colors">
            <div className="flex items-center gap-2 text-white/40 mb-3">
                {icon}
                <span className="text-xs font-bold uppercase tracking-tight">{label}</span>
            </div>
            <div className="flex items-end justify-between">
                <div className="text-3xl font-bold text-white">{value}</div>
                <div className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${trend.startsWith('+') ? 'text-green-400 bg-green-500/10' : 'text-white/40 bg-white/5'}`}>
                    {trend}
                </div>
            </div>
        </div>
    )
}

function Clock({ className }: { className?: string }) {
    return (
        <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <circle cx="12" cy="12" r="10" />
            <polyline points="12 6 12 12 16 14" />
        </svg>
    )
}

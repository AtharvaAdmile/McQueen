import { useParams, Link } from 'react-router-dom';
import { ArrowLeft, ExternalLink, Star, Clock, Sparkles } from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';
import { useResource } from '../hooks/useResources';
import { generateContent } from '../api/client';
import { Spinner, StatusBadge, TypeBadge } from '../components/common/UIComponents';
import { useState } from 'react';

export default function ResourceDetailPage() {
    const { id } = useParams();
    const { data: resource, isLoading, error } = useResource(id);
    const [generating, setGenerating] = useState(false);

    const handleGenerate = async () => {
        setGenerating(true);
        try {
            await generateContent({ resource_id: Number(id) });
        } finally {
            setGenerating(false);
        }
    };

    if (isLoading) return <div className="flex justify-center py-20"><Spinner size="lg" /></div>;
    if (error) return <div className="p-8 text-red-400">Error: {error.message}</div>;
    if (!resource) return <div className="p-8 text-surface-200/50">Resource not found</div>;

    let insights = [];
    try {
        insights = resource.key_insights ? JSON.parse(resource.key_insights) : [];
    } catch { /* ignore */ }

    return (
        <div className="p-6 lg:p-8 max-w-4xl mx-auto animate-fade-in">
            {/* Back */}
            <Link to="/" className="inline-flex items-center gap-1.5 text-sm text-surface-200/50 hover:text-white transition-colors mb-6">
                <ArrowLeft className="w-4 h-4" /> Back to Dashboard
            </Link>

            {/* Header */}
            <div className="glass-card p-6 mb-6">
                <div className="flex items-start justify-between gap-4 mb-4">
                    <h1 className="text-xl font-bold leading-snug flex-1">{resource.title}</h1>
                    <a href={resource.url} target="_blank" rel="noopener noreferrer" className="btn-ghost text-sm flex items-center gap-1.5 shrink-0">
                        <ExternalLink className="w-4 h-4" /> Open
                    </a>
                </div>

                <div className="flex flex-wrap items-center gap-2 mb-4">
                    <TypeBadge type={resource.resource_type} />
                    <StatusBadge status={resource.status} />
                    <span className="text-xs text-surface-200/40">Source: {resource.source}</span>
                    {resource.authors && <span className="text-xs text-surface-200/40">By: {resource.authors}</span>}
                    {resource.stars > 0 && (
                        <span className="flex items-center gap-1 text-xs text-amber-400">
                            <Star className="w-3 h-3" /> {resource.stars.toLocaleString()}
                        </span>
                    )}
                </div>

                {resource.tags?.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 mb-4">
                        {resource.tags.map((tag) => (
                            <span key={tag.id} className="badge-indigo text-xs">{tag.name}</span>
                        ))}
                    </div>
                )}

                {resource.discovered_at && (
                    <p className="text-xs text-surface-200/40 flex items-center gap-1">
                        <Clock className="w-3 h-3" />
                        Discovered {formatDistanceToNow(new Date(resource.discovered_at), { addSuffix: true })}
                    </p>
                )}
            </div>

            {/* Summary */}
            {resource.summary && (
                <div className="glass-card p-6 mb-6">
                    <h2 className="text-sm font-semibold text-brand-300 mb-3 uppercase tracking-wider">AI Summary</h2>
                    <p className="text-sm text-surface-200/80 leading-relaxed">{resource.summary}</p>
                </div>
            )}

            {/* Key Insights */}
            {insights.length > 0 && (
                <div className="glass-card p-6 mb-6">
                    <h2 className="text-sm font-semibold text-brand-300 mb-3 uppercase tracking-wider">Key Insights</h2>
                    <ul className="space-y-2">
                        {insights.map((insight, i) => (
                            <li key={i} className="flex items-start gap-2 text-sm text-surface-200/70">
                                <span className="w-5 h-5 rounded-full bg-brand-600/30 text-brand-300 text-[10px] font-bold flex items-center justify-center shrink-0 mt-0.5">
                                    {i + 1}
                                </span>
                                {insight}
                            </li>
                        ))}
                    </ul>
                </div>
            )}

            {/* Description */}
            {resource.description && (
                <div className="glass-card p-6 mb-6">
                    <h2 className="text-sm font-semibold text-surface-200/50 mb-3 uppercase tracking-wider">Description</h2>
                    <p className="text-sm text-surface-200/60 leading-relaxed">{resource.description}</p>
                </div>
            )}

            {/* Relevance Score */}
            {resource.relevance_score != null && (
                <div className="glass-card p-6 mb-6">
                    <h2 className="text-sm font-semibold text-surface-200/50 mb-3 uppercase tracking-wider">Relevance Score</h2>
                    <div className="flex items-center gap-3">
                        <div className="flex-1 h-2 bg-white/10 rounded-full overflow-hidden">
                            <div
                                className="h-full rounded-full bg-gradient-to-r from-brand-500 to-purple-500 transition-all duration-500"
                                style={{ width: `${(resource.relevance_score * 100).toFixed(0)}%` }}
                            />
                        </div>
                        <span className="text-sm font-bold text-brand-300">{(resource.relevance_score * 100).toFixed(0)}%</span>
                    </div>
                </div>
            )}

            {/* Actions */}
            <div className="flex gap-3">
                <button onClick={handleGenerate} disabled={generating} className="btn-primary flex items-center gap-2">
                    <Sparkles className="w-4 h-4" />
                    {generating ? 'Generating…' : 'Generate Content'}
                </button>
            </div>
        </div>
    );
}

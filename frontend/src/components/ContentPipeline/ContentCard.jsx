import { useState } from 'react';
import { PenTool, Eye, Trash2, Twitter, Linkedin, BookOpen } from 'lucide-react';

const PLATFORM_ICONS = {
    twitter: Twitter,
    linkedin: Linkedin,
    medium: BookOpen,
};

const PLATFORM_COLORS = {
    twitter: 'text-sky-400',
    linkedin: 'text-blue-400',
    medium: 'text-emerald-400',
};

export default function ContentCard({ idea, onUpdate }) {
    const [expanded, setExpanded] = useState(false);
    const Icon = PLATFORM_ICONS[idea.platform] || PenTool;

    return (
        <div className="glass-card-hover p-5 animate-slide-up">
            {/* Header */}
            <div className="flex items-start justify-between gap-3 mb-3">
                <div className="flex items-center gap-2">
                    <Icon className={`w-4 h-4 ${PLATFORM_COLORS[idea.platform] || 'text-surface-200/60'}`} />
                    <span className="text-xs font-medium uppercase tracking-wider text-surface-200/50">
                        {idea.platform}
                    </span>
                </div>
                <span className={`badge ${idea.status === 'ready' ? 'badge-green' : 'badge-indigo'}`}>
                    {idea.status}
                </span>
            </div>

            <h3 className="font-semibold text-sm mb-2">{idea.title}</h3>

            {idea.hook && (
                <p className="text-xs text-brand-300/80 italic mb-2">"{idea.hook}"</p>
            )}

            {expanded && idea.body && (
                <div className="mt-3 p-3 bg-white/5 rounded-lg text-xs text-surface-200/70 whitespace-pre-wrap max-h-60 overflow-y-auto">
                    {idea.body}
                </div>
            )}

            {idea.hashtags && (
                <p className="text-[11px] text-brand-400/60 mt-2">{idea.hashtags}</p>
            )}

            {/* Actions */}
            <div className="flex items-center gap-2 mt-3 pt-3 border-t border-white/5">
                <button
                    onClick={() => setExpanded(!expanded)}
                    className="btn-ghost text-xs flex items-center gap-1"
                >
                    <Eye className="w-3 h-3" />
                    {expanded ? 'Collapse' : 'Preview'}
                </button>
                {idea.status === 'draft' && (
                    <button
                        onClick={() => onUpdate?.(idea.id, { status: 'ready' })}
                        className="btn-primary text-xs py-1.5"
                    >
                        Mark Ready
                    </button>
                )}
            </div>
        </div>
    );
}

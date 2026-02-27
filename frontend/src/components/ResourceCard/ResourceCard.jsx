import { Link } from 'react-router-dom';
import { ExternalLink, Star, Clock } from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';
import { StatusBadge, TypeBadge } from '../common/UIComponents';

export default function ResourceCard({ resource }) {
    const timeAgo = resource.discovered_at
        ? formatDistanceToNow(new Date(resource.discovered_at), { addSuffix: true })
        : '';

    return (
        <Link
            to={`/resources/${resource.id}`}
            className="glass-card-hover p-5 block animate-slide-up"
        >
            {/* Header */}
            <div className="flex items-start justify-between gap-3 mb-3">
                <h3 className="font-semibold text-sm leading-snug line-clamp-2 flex-1">
                    {resource.title}
                </h3>
                <a
                    href={resource.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    onClick={(e) => e.stopPropagation()}
                    className="text-surface-200/40 hover:text-brand-400 transition-colors shrink-0"
                >
                    <ExternalLink className="w-4 h-4" />
                </a>
            </div>

            {/* Description */}
            {resource.description && (
                <p className="text-xs text-surface-200/60 line-clamp-2 mb-3">
                    {resource.description}
                </p>
            )}

            {/* Tags */}
            {resource.tags?.length > 0 && (
                <div className="flex flex-wrap gap-1.5 mb-3">
                    {resource.tags.slice(0, 4).map((tag) => (
                        <span
                            key={tag.id}
                            className="px-2 py-0.5 rounded-md text-[10px] font-medium bg-white/5 text-surface-200/70 border border-white/5"
                        >
                            {tag.name}
                        </span>
                    ))}
                    {resource.tags.length > 4 && (
                        <span className="text-[10px] text-surface-200/40">+{resource.tags.length - 4}</span>
                    )}
                </div>
            )}

            {/* Footer */}
            <div className="flex items-center justify-between pt-2 border-t border-white/5">
                <div className="flex items-center gap-2">
                    <TypeBadge type={resource.resource_type} />
                    <StatusBadge status={resource.status} />
                </div>
                <div className="flex items-center gap-3 text-[11px] text-surface-200/40">
                    {resource.stars > 0 && (
                        <span className="flex items-center gap-1">
                            <Star className="w-3 h-3" /> {resource.stars.toLocaleString()}
                        </span>
                    )}
                    {timeAgo && (
                        <span className="flex items-center gap-1">
                            <Clock className="w-3 h-3" /> {timeAgo}
                        </span>
                    )}
                </div>
            </div>
        </Link>
    );
}

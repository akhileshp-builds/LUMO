import { Archive, MoreHorizontal, Pencil, Pin, PinOff, Trash2 } from "lucide-react";
import { NavLink } from "react-router-dom";
import { Dropdown } from "../../../components/ui/Dropdown";

export function ConversationItem({
  conversation,
  onSelect,
  onRenameClick,
  onTogglePin,
  onToggleArchive,
  onDeleteClick,
}) {
  return (
    <div className="group relative flex items-center">
      <NavLink
        to={`/chat/${conversation.id}`}
        onClick={onSelect}
        className={({ isActive }) =>
          `flex min-w-0 flex-1 items-center gap-2 rounded-lg px-2.5 py-2 pr-8 text-sm transition-colors ${
            isActive
              ? "bg-accent-soft font-medium text-accent dark:text-blue-200"
              : "text-text-secondary hover:bg-bg-secondary hover:text-text-primary"
          }`
        }
      >
        {conversation.isPinned ? <Pin className="h-3.5 w-3.5 shrink-0 text-accent" /> : null}
        <span className="truncate">{conversation.title}</span>
      </NavLink>

      <div className="absolute right-1 opacity-0 transition-opacity group-focus-within:opacity-100 group-hover:opacity-100">
        <Dropdown
          align="right"
          trigger={({ open }) => (
            <button
              type="button"
              aria-label={`Actions for ${conversation.title}`}
              aria-expanded={open}
              className="rounded-md p-1 text-text-muted hover:bg-bg-tertiary hover:text-text-primary"
            >
              <MoreHorizontal className="h-4 w-4" />
            </button>
          )}
          items={[
            {
              label: conversation.isPinned ? "Unpin" : "Pin to top",
              icon: conversation.isPinned ? PinOff : Pin,
              onClick: () => onTogglePin(conversation),
            },
            {
              label: "Rename",
              icon: Pencil,
              onClick: () => onRenameClick(conversation),
            },
            {
              label: conversation.isArchived ? "Unarchive" : "Archive",
              icon: Archive,
              onClick: () => onToggleArchive(conversation),
            },
            { divider: true },
            {
              label: "Delete",
              icon: Trash2,
              danger: true,
              onClick: () => onDeleteClick(conversation),
            },
          ]}
        />
      </div>
    </div>
  );
}

/**
 * Group conversations into Pinned, Today, Yesterday, Previous 7 Days, and Older buckets.
 */
export function groupConversationsByDate(
  conversations = [],
  { includePinned = true, referenceDate = new Date() } = {}
) {
  const startOfToday = new Date(
    referenceDate.getFullYear(),
    referenceDate.getMonth(),
    referenceDate.getDate()
  );
  const startOfYesterday = new Date(startOfToday);
  startOfYesterday.setDate(startOfToday.getDate() - 1);
  const startOfSevenDays = new Date(startOfToday);
  startOfSevenDays.setDate(startOfToday.getDate() - 7);

  const buckets = {
    Pinned: [],
    Today: [],
    Yesterday: [],
    "Previous 7 Days": [],
    Older: [],
  };

  for (const conv of conversations) {
    if (includePinned && conv.isPinned) {
      buckets.Pinned.push(conv);
      continue;
    }

    const timestamp = new Date(conv.lastMessageAt || conv.createdAt || 0);
    if (Number.isNaN(timestamp.getTime())) {
      buckets.Older.push(conv);
      continue;
    }

    if (timestamp >= startOfToday) {
      buckets.Today.push(conv);
    } else if (timestamp >= startOfYesterday) {
      buckets.Yesterday.push(conv);
    } else if (timestamp >= startOfSevenDays) {
      buckets["Previous 7 Days"].push(conv);
    } else {
      buckets.Older.push(conv);
    }
  }

  return Object.entries(buckets)
    .filter(([, items]) => items.length > 0)
    .map(([label, items]) => ({ label, items }));
}

export function truncateText(text, max = 48) {
  const clean = String(text || '').replace(/\s+/g, ' ').trim();
  return clean.length <= max ? clean : `${clean.slice(0, max)}…`;
}

const defaultTimelineLabels = {
  reviewInbox: 'Review classified inbox',
  courseReg: 'Course registration window',
  tuition: 'Tuition & deadline check',
  composeEmail: 'Compose formal email',
  morningReview: 'Morning inbox review',
  lunch: 'Lunch break',
  advisor: 'Advisor meeting',
  prepareEmail: 'Prepare formal email',
  syncInbox: 'Sync inbox',
};

export function buildDayTimeline(emails, compact = false, labels = {}) {
  const L = { ...defaultTimelineLabels, ...labels };
  const urgent = emails
    .filter((e) => e.label === 'Urgent')
    .slice(0, compact ? 3 : 5)
    .map((e) => truncateText(e.subject, compact ? 36 : 56));

  if (compact) {
    return [
      { time: '9 AM', events: [{ left: '6%', width: '40%', tone: 'purple', title: urgent[0] || L.reviewInbox }] },
      { time: '11 AM', events: [{ left: '48%', width: '34%', tone: 'blue', title: urgent[1] || L.courseReg }] },
      { time: '1 PM', events: [{ left: '8%', width: '54%', tone: 'purple', title: urgent[2] || L.tuition }] },
      { time: '3 PM', events: [{ left: '28%', width: '30%', tone: 'blue', title: L.composeEmail }] },
      { time: '5 PM', events: [] },
    ];
  }

  return [
    { time: '8 AM', events: [{ left: '4%', width: '28%', tone: 'blue', title: L.morningReview }] },
    { time: '9 AM', events: [{ left: '6%', width: '42%', tone: 'purple', title: urgent[0] || L.reviewInbox }] },
    { time: '10 AM', events: [] },
    { time: '11 AM', events: [{ left: '44%', width: '36%', tone: 'blue', title: urgent[1] || L.courseReg }] },
    { time: '12 PM', events: [{ left: '18%', width: '24%', tone: 'purple', title: L.lunch }] },
    { time: '1 PM', events: [{ left: '8%', width: '56%', tone: 'purple', title: urgent[2] || L.tuition }] },
    { time: '2 PM', events: [] },
    { time: '3 PM', events: [{ left: '24%', width: '34%', tone: 'blue', title: urgent[3] || L.advisor }] },
    { time: '4 PM', events: [{ left: '52%', width: '30%', tone: 'purple', title: urgent[4] || L.prepareEmail }] },
    { time: '5 PM', events: [{ left: '10%', width: '22%', tone: 'blue', title: L.syncInbox }] },
    { time: '6 PM', events: [] },
  ];
}

const defaultEventLabels = {
  unknown: 'Unknown',
  urgentMail: 'Urgent academic email',
  reviewInbox: 'Review classified inbox',
  checkLabels: 'Check PhoBERT labels for today',
  courseRegReminder: 'Course registration reminder',
  regReminder: 'Verify academic email notifications',
  composeEmail: 'Compose formal email',
  composeTemplate: 'Use VKU templates if replying',
  academicOffice: 'Academic Office',
  assistant: 'VKU Assistant',
};

export function buildCalendarEvents(emails, labels = {}) {
  const L = { ...defaultEventLabels, ...labels };
  const items = [];

  for (const mail of emails) {
    if (mail.label !== 'Urgent') continue;

    const deadlines = Array.isArray(mail.deadline) ? mail.deadline : [];
    if (deadlines.length > 0) {
      for (const deadline of deadlines.slice(0, 2)) {
        items.push({
          title: truncateText(mail.subject, 64),
          detail: truncateText(deadline, 80),
          sender: mail.sender_name || mail.sender_email || L.unknown,
          tone: 'purple',
          source: 'deadline',
        });
      }
      continue;
    }

    items.push({
      title: truncateText(mail.subject, 64),
      detail: L.urgentMail,
      sender: mail.sender_name || mail.sender_email || L.unknown,
      tone: 'purple',
      source: 'urgent',
    });
  }

  const defaults = [
    { title: L.reviewInbox, detail: L.checkLabels, sender: L.assistant, tone: 'blue', source: 'system' },
    { title: L.courseRegReminder, detail: L.regReminder, sender: L.academicOffice, tone: 'blue', source: 'system' },
    { title: L.composeEmail, detail: L.composeTemplate, sender: L.assistant, tone: 'purple', source: 'system' },
  ];

  return [...items, ...defaults].slice(0, 8);
}

export function formatTodayLabel(locale = 'en', date = new Date()) {
  return formatDateLabel(date, locale);
}

export function formatDateLabel(date, locale = 'en') {
  return date.toLocaleDateString(locale === 'vi' ? 'vi-VN' : 'en-US', {
    weekday: 'long',
    month: 'long',
    day: 'numeric',
    year: 'numeric',
  });
}

export function formatShortDay(date, locale = 'en') {
  return date.toLocaleDateString(locale === 'vi' ? 'vi-VN' : 'en-US', {
    weekday: 'short',
    day: 'numeric',
  });
}

export function formatMonthYear(date, locale = 'en') {
  return date.toLocaleDateString(locale === 'vi' ? 'vi-VN' : 'en-US', {
    month: 'long',
    year: 'numeric',
  });
}

export function formatWeekRange(weekStart, locale = 'en') {
  const weekEnd = addDays(weekStart, 6);
  const loc = locale === 'vi' ? 'vi-VN' : 'en-US';
  const start = weekStart.toLocaleDateString(loc, { day: 'numeric', month: 'short' });
  const end = weekEnd.toLocaleDateString(loc, { day: 'numeric', month: 'short', year: 'numeric' });
  return `${start} – ${end}`;
}

export function startOfDay(date) {
  const value = new Date(date);
  value.setHours(0, 0, 0, 0);
  return value;
}

export function addDays(date, days) {
  const value = new Date(date);
  value.setDate(value.getDate() + days);
  return value;
}

export function startOfWeek(date) {
  const value = startOfDay(date);
  const weekday = value.getDay();
  const diff = weekday === 0 ? -6 : 1 - weekday;
  return addDays(value, diff);
}

export function startOfMonth(date) {
  const value = startOfDay(date);
  value.setDate(1);
  return value;
}

export function isSameDay(left, right) {
  return startOfDay(left).getTime() === startOfDay(right).getTime();
}

export function isSameMonth(left, right) {
  return left.getFullYear() === right.getFullYear() && left.getMonth() === right.getMonth();
}

function toIsoDate(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

const TIMELINE_HOURS = Array.from({ length: 24 }, (_, hour) => hour);

export function parseEventDate(value) {
  if (!value) return null;
  const dateOnly = /^\d{4}-\d{2}-\d{2}$/.test(value);
  if (dateOnly) {
    const [year, month, day] = value.split('-').map(Number);
    const parsed = new Date(year, month - 1, day, 9, 0, 0);
    return Number.isNaN(parsed.getTime()) ? null : parsed;
  }
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? null : parsed;
}

function formatHourLabel(hour, locale = 'en') {
  if (locale === 'vi') return `${String(hour).padStart(2, '0')}:00`;
  if (hour === 0) return '12 AM';
  if (hour === 12) return '12 PM';
  if (hour > 12) return `${hour - 12} PM`;
  return `${hour} AM`;
}

export function eventOccursOnDay(event, day) {
  const start = parseEventDate(event.start);
  if (!start) return false;
  if (event.all_day || event.allDay) {
    return (event.start || '').slice(0, 10) === toIsoDate(day);
  }
  const dayStart = startOfDay(day);
  const dayEnd = addDays(dayStart, 1);
  return start >= dayStart && start < dayEnd;
}

export function filterEventsInRange(events, rangeStart, rangeEnd) {
  return (events || []).filter((event) => {
    const start = parseEventDate(event.start);
    if (!start) return false;
    if (event.all_day || event.allDay) {
      const day = startOfDay(start);
      return day >= startOfDay(rangeStart) && day < addDays(startOfDay(rangeEnd), 1);
    }
    return start >= rangeStart && start < rangeEnd;
  });
}

function mapTimelineBlocks(items) {
  return items.map(({ event }, idx) => ({
    left: `${8 + idx * 22}%`,
    width: `${Math.min(36, 54 - idx * 8)}%`,
    tone: eventTone(event),
    title: event.title,
  }));
}

function eventTone(event) {
  if (event.source === 'email') return 'purple';
  return 'blue';
}

export function buildTimelineFromGoogleEvents(events, referenceDate = new Date(), locale = 'en') {
  const dayStart = startOfDay(referenceDate);
  const dayEnd = addDays(dayStart, 1);

  const dayEvents = (events || [])
    .filter((event) => eventOccursOnDay(event, referenceDate))
    .map((event) => ({ event, start: parseEventDate(event.start) }))
    .filter(({ start }) => start);

  const allDayEvents = dayEvents.filter(({ event }) => event.all_day || event.allDay);
  const timedEvents = dayEvents.filter(({ event }) => !(event.all_day || event.allDay));

  const slots = TIMELINE_HOURS.map((hour) => {
    const slotEvents = timedEvents.filter(({ start }) => start.getHours() === hour);
    return {
      time: formatHourLabel(hour, locale),
      hour,
      events: mapTimelineBlocks(slotEvents),
    };
  });

  if (allDayEvents.length > 0) {
    slots.unshift({
      time: locale === 'vi' ? 'Cả ngày' : 'All day',
      hour: null,
      events: mapTimelineBlocks(allDayEvents),
      allDay: true,
    });
  }

  return slots;
}

export function buildCompactTimelineFromGoogleEvents(
  events,
  referenceDate = new Date(),
  locale = 'en',
  maxSlots = 6,
) {
  const slots = buildTimelineFromGoogleEvents(events, referenceDate, locale).filter(
    (slot) => slot.events.length > 0,
  );
  return slots.slice(0, maxSlots);
}

export function buildWeekView(events, referenceDate = new Date(), locale = 'en') {
  const weekStart = startOfWeek(referenceDate);
  return Array.from({ length: 7 }, (_, index) => {
    const date = addDays(weekStart, index);
    const dayEvents = (events || []).filter((event) => eventOccursOnDay(event, date));
    return {
      date,
      label: formatShortDay(date, locale),
      isToday: isSameDay(date, new Date()),
      events: dayEvents.map((event) => ({
        id: event.id,
        title: event.title,
        tone: eventTone(event),
        allDay: event.all_day || event.allDay,
        start: event.start,
      })),
    };
  });
}

export function buildMonthView(events, referenceDate = new Date(), locale = 'en') {
  const monthStart = startOfMonth(referenceDate);
  const gridStart = startOfWeek(monthStart);
  const weekHeaders = Array.from({ length: 7 }, (_, index) => {
    const date = addDays(gridStart, index);
    return date.toLocaleDateString(locale === 'vi' ? 'vi-VN' : 'en-US', { weekday: 'short' });
  });

  const cells = Array.from({ length: 42 }, (_, index) => {
    const date = addDays(gridStart, index);
    const dayEvents = (events || []).filter((event) => eventOccursOnDay(event, date));
    return {
      date,
      day: date.getDate(),
      inMonth: isSameMonth(date, referenceDate),
      isToday: isSameDay(date, new Date()),
      events: dayEvents.slice(0, 2).map((event) => ({
        id: event.id,
        title: event.title,
        tone: eventTone(event),
      })),
      moreCount: Math.max(0, dayEvents.length - 2),
    };
  });

  return {
    monthLabel: formatMonthYear(referenceDate, locale),
    weekHeaders,
    cells,
  };
}

export function formatEventDateTime(value, locale = 'en', allDay = false) {
  const parsed = parseEventDate(value);
  if (!parsed) return value;
  if (allDay) {
    return parsed.toLocaleDateString(locale === 'vi' ? 'vi-VN' : 'en-US', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
    });
  }
  return parsed.toLocaleString(locale === 'vi' ? 'vi-VN' : 'en-US', {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function mapGoogleEvents(googleEvents) {
  return (googleEvents || []).map((event) => ({
    id: event.id,
    title: event.title,
    detail: event.description || '',
    sender: event.sender || (event.source === 'email' ? 'Email' : 'Google Calendar'),
    tone: eventTone(event),
    source: event.source,
    start: event.start,
    allDay: event.all_day,
  }));
}

export function mergeDisplayEvents(googleEvents, emailEvents, connected = false) {
  if (connected) {
    return mapGoogleEvents(googleEvents).sort((a, b) => {
      const da = parseEventDate(a.start)?.getTime() ?? 0;
      const db = parseEventDate(b.start)?.getTime() ?? 0;
      return da - db;
    });
  }
  if (googleEvents?.length) {
    return mapGoogleEvents(googleEvents);
  }
  return emailEvents;
}

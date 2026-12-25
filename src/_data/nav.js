// Site navigation. `key` = i18n key (src/_i18n/common.json) — the page's own name (its breadcrumb, its site-search
// entry); `menuKey` (optional) = the words the menus show instead, when the page's name is committee shorthand;
// `url` is language-neutral (templates prefix /es/ via the lurl filter).
// Each page lives in ONE place: Shop is top level (subscriptions, Book of the Month,
// catalogs, order forms); "Get involved" (like aagrapevine.org's own section) holds the
// service pages; "Committee" holds the committee's own pages — and, since round 41, Documents (the Library that was a
// top link and the committee's Portfolio, in one page).
// Since the UX review of November 2026: Meetings is a top link (it was the first entry under Committee, where a
// newcomer looking for a meeting never looked), the GVR pages say what they are in plain words in the menus
// ("Group reps (GVR/RLV)", "New rep orientation" — the pages keep their names), and "Share your story", the one
// entry for any member, leads Get involved.
const nav = {
  primary: [
    { key: "nav.whats_new", url: "/whats-new/", icon: "sparkles", page: "whats-new" },
    // Meetings: the committee's monthly meeting, Grapevine meetings in and near our Area, the weekly open meetings
    // and "New to AA?" (/meetings/#new-to-aa). It is also the first tab of the committee sub-nav.
    { key: "nav.meetings", url: "/meetings/", icon: "calendar-clock", page: "meetings", descKey: "nav.meetings_desc" },
    { key: "nav.read", url: "/read/", icon: "book-open", page: "read" },
    { key: "nav.listen", url: "/listen/", icon: "headphones", page: "listen" },
    { key: "nav.watch", url: "/watch/", icon: "circle-play", page: "watch" },
    { key: "nav.shop", url: "/shop/", icon: "shopping-bag", page: "shop", descKey: "nav.shop_desc" },
    {
      // Share your story first (any member can), then the representatives' pages (the corner, the orientation for new
      // ones, the monthly tools: the toolkit and the digest that passes the month's news on), then who got
      // published. The header menu, the phone drawer and the footer all follow this order.
      key: "nav.get_involved", icon: "hand-heart", children: [
        { key: "nav.contribute", url: "/contribute/", icon: "pen-line", page: "contribute", descKey: "nav.contribute_desc" },
        { key: "nav.gvr", menuKey: "nav.gvr_menu", url: "/gvr/", icon: "badge-check", page: "gvr", descKey: "nav.gvr_desc" },
        // GVR / RLV 101: six short sessions for new representatives (config/orientation.yml), with slides and a handout.
        { key: "nav.orientation", menuKey: "nav.orientation_menu", url: "/orientation/", icon: "sprout", page: "orientation", descKey: "nav.orientation_desc" },
        { key: "nav.monthly", url: "/monthly/", icon: "calendar-heart", page: "monthly", descKey: "nav.monthly_desc" },
        // Monthly digest: everything that was new on the site LAST month, to paste into a WhatsApp group
        // or send by e-mail; what is coming up this month is the Monthly toolkit's, just above.
        { key: "nav.digest", url: "/digest/", icon: "newspaper", page: "digest", descKey: "nav.digest_desc" },
        { key: "nav.published", url: "/published/", icon: "award", page: "published", descKey: "nav.published_desc" },
      ],
    },
    {
      key: "nav.committee", icon: "users", children: [
        { key: "nav.events", url: "/events/", icon: "calendar-days", page: "events", descKey: "nav.events_desc" },
        // Documents (round 41): the old Library (every official Grapevine, La Viña and AA document) and the old
        // Portfolio (the committee's own files from its Google Drive: reports, notes, slides, workshops, flyers,
        // forms) in one page, src/pages/documents.njk — search and filter them all. /library/ and /portfolio/ forward
        // here with their ?query and #anchor (library-redirect.njk, portfolio-redirect.njk); /documents/ — the
        // Portfolio's oldest address — is the page itself again, and its old #docs-… anchors still work.
        { key: "nav.documents", url: "/documents/", icon: "folder-open", page: "documents", descKey: "nav.documents_desc" },
        { key: "nav.photos", url: "/photos/", icon: "images", page: "photos", descKey: "nav.photos_desc" },
        // Bulletin: the committee's notices (Drive "bulletin" folder or content/bulletin/*.md). (It was
        // /announcements/ — announcements-redirect.njk keeps that address working.)
        { key: "nav.bulletin", url: "/bulletin/", icon: "megaphone", page: "bulletin", descKey: "nav.bulletin_desc" },
        // Games (round 40): the hub /games/ (src/pages/games.njk) and every game under it — Bingo (it was
        // /gvr/bingo/: gvr-bingo-redirect.njk keeps that address working), Word Search, Crossword, Missing Titles,
        // the Prize Wheel, the Raffle number picker. Every game page has pageKey "games", so this entry is marked
        // on all of them and their breadcrumb reads Home › Games › <game>. The list: src/_data/games.js.
        { key: "nav.games", url: "/games/", icon: "dices", page: "games", descKey: "nav.games_desc" },
        // Tracker: a service member's miles, purchases, gift subscriptions, giveaways and reimbursements,
        // kept only in the browser (src/pages/tracker.njk, CSV import / export). It was "Expense tracker"
        // under Get involved at /expenses/ (expenses-redirect.njk keeps that address working).
        { key: "nav.expenses", url: "/tracker/", icon: "receipt", page: "expenses", descKey: "nav.expenses_desc" },
      ],
    },
  ],
  // Pages outside the header menus. group "hub" → the "Stay updated" page (/stay-updated/: every way to keep up, in
  // one place), the first link of the footer's "Stay updated" column — right under it (round 51) the two groups to
  // join, the committee's e-mail group and La Viña's WhatsApp group, which are not pages and not in this list
  // (partials/footer.njk reads config/site.yml links.google_group / lv_whatsapp; La Viña's first on /es/; an empty
  // one is left out); group "stay" → that column's other links (after the official aagrapevine.org / aalavina.org
  // sites, before the RSS and calendar feeds, in this order: Instagram, QR Post); group "site" → the footer's bottom
  // bar (right side, with "Last updated"), except About, which is a button beside the e-mail and neta65.org ones
  // under the footer's about blurb. The phone drawer lists the entries of this list, in this order, under "More"
  // (except Search, which has its own button there). `icon`: a Lucide name, or a local icon from
  // src/_includes/icons (instagram).
  footer: [
    // Stay updated (src/pages/stay-updated.njk): the groups to join (round 51: the committee's e-mail group, La
    // Viña's WhatsApp group), the monthly e-mail digest, the calendar feeds, the RSS feed, Instagram, the app and
    // offline pages, WhatsApp sharing — one page that gathers them.
    { key: "nav.stay_updated", url: "/stay-updated/", page: "stay-updated", icon: "bell-ring", group: "hub" },
    // A media feed (like Listen / Watch), not a way to take part: footer + drawer "More", and linked
    // from /photos/ and the Stay updated page.
    { key: "nav.instagram", url: "/instagram/", page: "instagram", icon: "instagram", group: "stay" },
    // QR Post (/share/): the site's QR codes, the printable poster (with our two monthly meetings)
    // and table tent, ready-made messages — a way to pass the site on, so it sits with "Stay updated".
    { key: "nav.share", url: "/share/", page: "share", icon: "qr-code", group: "stay" },
    { key: "nav.about", url: "/about/", page: "about", icon: "info", group: "site" },
    // Accessibility: the reading settings explained, captions, ASL, audio, joining meetings by phone,
    // printing (src/pages/accessibility.njk). Also linked from the "Aa" panel.
    { key: "nav.accessibility", url: "/accessibility/", page: "accessibility", icon: "accessibility", group: "site" },
    // Saved pages & app (/offline/, src/pages/offline.njk): what is saved on this device, "Save key
    // pages" and the steps to install the site as an app, the visitor's own opened (they had a page of
    // their own — app-redirect.njk keeps its address working). The install notice (pwa.js) says the
    // steps are "always in the menu and at the bottom of every page": here, in the drawer's "More" and
    // the footer's bottom bar.
    { key: "nav.offline", url: "/offline/", page: "offline", icon: "hard-drive-download", group: "site" },
    { key: "nav.search", url: "/search/", page: "search", icon: "search", group: "site" },
    { key: "nav.status", url: "/status/", page: "status", icon: "activity", group: "site" },
  ],
};

// A dropdown group lists the pageKeys it holds, so the header can mark the
// section of the current page ("you are here") on the closed Get Involved/Committee button.
for (const item of nav.primary) if (item.children) item.pages = item.children.map((c) => c.page);

export default nav;

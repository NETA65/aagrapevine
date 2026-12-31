"""The tests Website update runs before it publishes (.github/workflows/update.yml, job "tests"; the job "publish"
waits for it): the offline tests in tests/ — the Code check's (.github/workflows/check.yml, which only reports on a
change) — that test the CODE, so a change that breaks the code never goes live; the site keeps the version before.

Left out — the Code check still runs them, and goes red on the push that made the problem:

  * DATA_TESTS judge the bot's synced data (data/site) against a fixed expectation, so their answer can change
    between two runs without anybody's commit (a video gone from the channel's list, an event title from another
    calendar). A test belongs there only when it reads the synced data AND expects something of it that the data
    alone can break; a test of the code on that data (whatever the data says, the page must match it) stays here.
  * CONTENT_TESTS judge what the committee edits — content/, config/, data/translations/glossary.yml and
    overrides.yml — or the documentation (README.md, docs/, how-to/, the READMEs in content/ and config/): an
    event date without its year, a booth.csv row, an archive export, a setting nobody reads yet, a post's title as
    written today. The sync and the build already leave out what they cannot read, so no test here may keep the site —
    the morning's new day and quote included — from updating because of what the committee edits, now or later. (The
    build itself still refuses a few of their mistakes, as the docs say: a config/site.yml YAML cannot read, and under
    I18N_STRICT a mistake in config/carry.yml, orientation.yml, history.yml, expenses.yml or a deck —
    eleventy/build-warnings.js configProblem; that is not the tests' doing.)
  * LIST_CHECKS check these lists themselves (tests/test_automation.py, GateLists: the gate's tests once more, on a
    copy of the repository whose committee files were edited and whose documentation is gone — minutes of work).

"Later" is why the lists must be complete: the job runs this only for code it has not passed yet (a fingerprint of
everything in git but the bot's own data, the committee's files and the documentation is remembered in GitHub's
Actions cache), so the daily data runs, the committee's content and settings changes and documentation edits — the
same code — publish without running the tests again; a test here that judged one of those files would fail only on
the next change of the code, and keep every run from publishing until somebody fixed that file.

When a test fails, the run summary says which failing tests read the committee's files or the documentation (as
far as Python saw them open one): what they found there may be what changed since the tests last passed.

    python -m scripts.ops.gate_tests        # exit 0: every test passed (or was skipped), 1: one failed (or none found)

It writes what happened to the run summary ($GITHUB_STEP_SUMMARY). Standard library only.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import unittest
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TESTS = ROOT / "tests"
# test id (as `python -m unittest discover -s tests` names it) → what it judges
DATA_TESTS: dict[str, str] = {
    "test_booth_csv.Real.test_videos_and_episodes_are_the_official_ones":
        "the booth file's videos and episodes against the day's lists of the channel and the podcasts",
    "test_event_tone.EventToneTest.test_repository_events":
        "the colours of the day's events (data/site/events.json), outside calendars included",
    "test_bulletin.Rendering.test_the_real_post_lists_its_sections":
        "the sections of the day's bulletin posts, Google Drive's included",
    "test_presentations_build.Json.test_a_value_for_every_live_key":
        "the day's weekly open meetings, Book of the Month and story lines in the presentations' live slides",
    "test_r12_u2_contribute.RealData.test_la_vinas_topics_and_their_links":
        "La Viña's suggested topics in the day's editorial calendar: the recorder's list and their \"Record a story\" links",
    "test_r12_u1_listen.SharePages.test_spanish_credit_lines_write_the_month_in_lower_case":
        "the day's magazine issues as the Spanish Read and Published pages name them in a story's Share (a name of its "
        "own with a year, \"Edición especial 2027\", fails it): SpanishCredits tests the same code on data of its own",
    "test_booth_build.Gallery.test_todays_albums":
        "the day's Photos-page albums (data/site/drive.json) against config/site.yml booth.photos: each world and "
        "archive name has its album (a renamed Drive folder fails it); today's \"2026 Displays\" photos are there with "
        "no credit line",
    "test_bingo_csv.Real.test_the_build_fills_every_square":
        "the bingo cards' meeting squares, filled in from the day's weekly open meetings (data/site/weekly_open.json) "
        "and config/site.yml: a meeting the day's data no longer has leaves its square out",
    "test_r37_search.RealIndex.test_the_size_budget":
        "the site search's index of the day's data (data/site): each language's under 4,000,000 bytes (the build's "
        "heads-up comes from 3,200,000; 1,600,000 was the limit until round 39)",
    "test_r37_search.RealIndex.test_the_query_table_on_the_days_data":
        "the site search on the day's data: the flyers, an assembly, the current issues and Book of the Month the day's "
        "data has (data/site/drive.json, events.json, articles.json, shop.json) found by the round-37 query table, the "
        "next workshop before a flyer of one that is over, the next committee meeting near the top",
    "test_r37_search.RealIndex.test_every_new_kind_is_there":
        "the site search on the day's data: the day's flyers and current issues (data/site/drive.json, articles.json) "
        "among its entries",
    "test_r35_ev_weight.Budget.test_what_a_reader_without_a_browser_takes_from_the_page":
        "/events/ built from the day's events (data/site/events.json): its text and link addresses under 170,000 "
        "characters in each language — one more monthly series (config/site.yml recurring_events, dated through "
        "events_until) or many more events can pass it; ThePage tests the cards' own weight on events of its own",
    "test_r40_missing_titles.RealPool.test_enough_covers_for_the_presets":
        "Missing Titles on the day's books (data/site/shop.json books, their art files in src/assets/cache/shop/books): "
        "enough covers with art of each store for the game's presets (a store's listing that lost its books, or a sync "
        "that kept no art, fails it); the game's code is tested on books of its own (FIXTURE)",
    "test_r40_missing_titles.RealPool.test_every_preset_on_the_days_books":
        "Missing Titles on the day's books: every preset, store, difficulty and format laid out on their titles (a "
        "store's new title too long for a card or a key fails it) and one book a family on a sheet (the day's "
        "translations, data/site/shop.json title_tr, make the families); the code is tested on FIXTURE",
    "test_r37_search.RealIndex.test_nothing_says_how_to_join":
        "the site search's index of the day's data: no Zoom ID or meeting link in it, whatever the day's Instagram "
        "captions, events and weekly open meetings say (data/site/instagram.json, events.json, weekly_open.json)",
    "test_r41_documents.Union.test_every_card_of_both_pages_once_and_nothing_else":
        "the Documents page's list on the day's data (data/site/pdfs.json, drive.json): every document the Library "
        "listed and every file the Portfolio listed, each once — a kind of Drive file the sync never had before can set "
        "the two old rules apart; Union.test_the_same_on_made_up_files tests the code on files of its own",
    "test_r41_documents.NoOldLinks.test_the_built_site_links_neither_old_page":
        "the whole site built from the day's data and the committee's files: no link to /library/ or /portfolio/ (they "
        "only forward to /documents/ since round 41) and no #docs- anchor in any text file it writes (pages, feeds, "
        "llms.txt, sitemap, search indexes, sw.js, manifest, calendars) — a bulletin or event text that links one "
        "fails it; NoOldLinks.test_no_code_links_the_old_pages checks the code itself, "
        "NoOldLinks.test_the_scan_finds_a_link_in_any_text_file the scan",
}

# test id prefix (a class, or one test) → which of the committee's files (or which documentation) it judges
CONTENT_TESTS: dict[str, str] = {
    # ---- config/site.yml links
    "test_about_links.AboutMeetingLinks.":
        "config/site.yml links: About's three meeting links (aa.org's finder, the Area's meetings, its Spanish meetings)",
    # ---- content/
    "test_content_events.ContentEvents.":
        "every event file in content/events (a date without its year, an offset that is not Central time …)",
    "test_events_feeds.ConfirmedFiles.test_the_real_files":
        "content/events: the workshops the committee confirmed, and the Summer Assembly's venue still to be announced",
    "test_events_feeds.FlyersOnTheEventsPage.test_the_six_workshops_link_their_drive_copies":
        "content/events: the six workshops' flyer: lines (their Drive copies) and the notes above them",
    "test_events_feeds.OnlineAndHybridEvents.test_the_readme_says_the_same":
        "content/events/README.md (documentation): a flyer for a file there gets a name without a date",
    # (round 44) the Area's three GSR/DCM orientations of January 2027, as the owner confirmed them
    "test_r44_events.":
        "content/events: the three GSR/DCM orientations of January 2027 (1 to 5:30 PM, hybrid on one Zoom meeting with "
        "one passcode, bilingual, their flyer, the agenda's link, the meeting ID and passcode in a line of their own) "
        "and their pages, calendar entries and machine copies made of those files",
    # (round 46) the four Grapevine Area Chairs Service Meetings of 2027, as the owner gave them (its other classes test
    # the code — `online:` / `contact:`, the "Ask by e-mail for the Zoom link" button — on made-up events: the gate runs
    # those)
    "test_r46_events.TheFiles.":
        "content/events: the four Grapevine Area Chairs Service Meetings of 2027 (Wednesdays, 3 to 4 PM Central with "
        "the day's offset, host: gv, online: zoom with no link, contact: grapevine@neta65.org, the text and its "
        "Spanish with the four time zones)",
    "test_r46_events.TheirPages.":
        "content/events: the four Area Chairs Service Meetings built — their pages, cards, filters, calendar entries "
        "(21:00Z / 20:00Z) and the Status page made of those files",
    # (round 54) an event file's `passcode:` line (its other classes test the code on made-up files and events)
    "test_r54_passcode.TheFiles.":
        "content/events: the four events of January 2027 held on Zoom give their passcode in a `passcode: \"…\"` line "
        "right under meeting_id: — the very passcode their text says in both languages, the sentence still in the text "
        "for the calendars —, every file with the line says the line's passcode in each text it writes and no other, "
        "the town hall that is over has none, and no file has a passcode line the site cannot use "
        "(no quotes, a character or a length no Zoom passcode has, no link and no meeting ID)",
    "test_r54_passcode.TheGuides.":
        "the guides — content/events/README.md, how-to/flyers-and-events.md, docs/DATA_SCHEMA.md: the passcode line, "
        "its quotes, where it shows; none still says an event file has no line for it",
    "test_booth_csv.Real.":
        "content/booth/booth.csv, the booth display's list the committee edits",
    "test_booth_page.Strings.test_every_topic_of_the_booth_file_has_its_words":
        "content/booth/booth.csv: each tag has its words in src/_i18n/booth.json",
    "test_r12_u5_gvr.DailyQuestionsRealCsv.":
        "content/booth/booth.csv: the question of the day About and the GVR / RLV corner carry, from its real rows",
    "test_r20_secondary.Booth.test_the_csv_rows":
        "content/booth/booth.csv: the committee meeting's rows (online, not Zoom; the guest speakers from Dec 17, "
        "2026, in words that say it is not a business meeting) and the Grapevine Meeting's row, and their QR codes",
    "test_bingo_csv.Real.":
        "content/bingo/bingo.csv, the bingo cards' squares (Committee › Games) the committee edits: no problem, enough "
        "squares in both languages for a 10×10 card, the meetings and the contact pinned, the meeting lines in the "
        "words config/site.yml's meetings give",
    # (round 40) the Prize Wheel's ready-made prizes
    "test_prize_wheel_csv.Real.":
        "content/games/prize-wheel.csv, the Prize Wheel's ready-made prizes (Committee › Games) the committee edits: no "
        "problem, both languages on every row, 8 prizes marked default for a new wheel, every one fitting a segment",
    "test_r34_bingo.RealContent.":
        "content/bingo/bingo.csv and config/site.yml, in a build of the bingo pages of their own (the module's other "
        "classes build from tests/fixtures/bingo_csv/pool.csv): at least 200 squares on the bingo page, the e-mail "
        "grapevine@neta65.org, our Grapevine Meeting's and committee meeting's lines on the page and — the three "
        "squares pinned \"Always on every card\" — on the default card in both languages, its words at 6 pt or more",
    "test_word_search_csv.Real.":
        "content/games/word-search.csv, the Word Search's words (Committee › Games) the committee edits: no problem, "
        "enough words in both languages for every difficulty, the owner's 15 words there",
    # (round 52) Three on the Vine's question cards
    "test_tic_tac_toe_csv.Real.":
        "content/games/tic-tac-toe.csv, Three on the Vine's question cards (Committee › Games) the committee edits: no "
        "problem, a source on every row, 4 level-1 cards of every theme in each language, every card language and "
        "difficulty able to start, and the bank's targets (60 rows a language, 30 of levels 2–3)",
    # (round 40) the Crossword's clues
    "test_crossword_csv.Real.":
        "content/games/crossword.csv, the crossword's clues (Committee › Games) the committee edits: no problem, both "
        "languages, enough clues of each level for every difficulty, where each fact was checked",
    # (round 40) the Raffle number picker: its guides, as they are written
    "test_r40_raffle.Docs.":
        "how-to/raffle.md and the Raffle section of content/games/README.md (documentation): what the guides say of the "
        "page, its limits and its files",
    "test_writers_archive.RealFiles.":
        "the owner's archive exports in content/archive",
    "test_price_changes.Bulletin.":
        "content/bulletin: the post of January 1, 2027 about the new prices, word for word",
    "test_r25_holiday_offers.Bulletin.":
        "content/bulletin: the pinned post of November 11, 2026 — the holiday gift offers, free shipping and the prices "
        "of January 1, 2027 —, its facts, links and words",
    "test_bulletin.Place.test_the_folder_its_help_and_the_example":
        "content/bulletin: its README and _example.md, the committee's template, as they are",
    "test_bulletin_publish.Header.test_the_template_parses":
        "content/bulletin/_example.md, the committee's template: a valid post that shows publish:",
    "test_r24_retired_room.TheRetiredRoom.":
        "content/, config/, the documentation (and the code): the committee's retired Zoom room (its meeting ID and "
        "passcode before Google Meet) written in no text — the October 3, 2026 workshop's file names only its place; "
        "nor in a build of the event pages",
    # ---- config/
    "test_settings_used.SettingsAreRead.test_every_setting_in_site_yml_is_read":
        "config/site.yml: a setting the committee added that no code reads yet",
    "test_settings_used.SettingsAreRead.test_every_setting_in_the_other_settings_files_is_read":
        "the other files in config/: a setting the committee added that no code reads yet",
    "test_settings_used.SettingsAreRead.test_the_lists_of_exceptions_are_current":
        "the settings check's exception lists against the settings the committee keeps in config/",
    "test_settings_used.ReadsExist.test_every_setting_the_templates_read_is_there":
        "config/site.yml: each setting the templates read without a default is there (one the committee deleted)",
    "test_settings_used.ReadsExist.test_every_setting_the_build_reads_is_there":
        "config/site.yml: each setting the build's JavaScript reads without a default is there",
    "test_settings_used.ReadsExist.test_every_setting_the_sync_reads_is_there":
        "config/site.yml: each setting the sync reads without a default is there",
    "test_site_links.Settings.test_every_link_a_template_reads_exists":
        "config/site.yml links: each link a template reads is there (one the committee deleted)",
    "test_site_links.Settings.test_every_link_in_the_settings_is_used":
        "config/site.yml links: a link the committee added that no page uses yet",
    "test_site_links.SpanishTwins.test_every_twin_in_the_settings_is_shown":
        "config/site.yml links: a Spanish twin the committee added that no page shows yet",
    "test_site_links.Settings.test_settings_that_did_nothing_are_gone":
        "config/site.yml: the settings that did nothing stay out; La Viña's record-your-story page",
    "test_site_links.LaVinaWorkshopName.":
        "config/site.yml and config/presentations: La Viña's monthly workshop under the one name La Viña uses",
    "test_price_changes.Settings.test_the_settings_file_has_no_mistakes":
        "config/site.yml price_changes, as written",
    "test_price_changes.Settings.test_the_letters_reason_is_given_whole":
        "config/site.yml price_changes: the January 1, 2027 block's reason (why / why_es), AA Grapevine's own list, whole",
    "test_r21_offers.RealSettings.":
        "config/site.yml store_offers, as written: the free shipping of 2026 and the patterns that find its banners",
    "test_r25_holiday_offers.RealSettings.":
        "config/site.yml store_offers, as written: the holiday gift offers of 2026, their words and offer pages",
    "test_r25_lavina_podcast.RealSettings.":
        "config/site.yml sources.podcasts and lavina_weekly_open, as written: the three shows (La Viña's open-meeting "
        "show lvo) and La Viña's meeting page",
    "test_r26c_weekly_link.RealSettings.":
        "config/site.yml grapevine_weekly_open and lavina_weekly_open, as written: the full Zoom links of their room, "
        "the two flyer patterns, La Viña's summaries; the flyers' titles in data/translations/overrides.yml",
    "test_r25_holiday_offers.ShopPages.":
        "config/site.yml store_offers (and the bulletin post's /shop/ links): a build of the Shop and November's "
        "toolkit with the committee's two offers",
    "test_run_names.OtherTitles.test_the_morning_check_names_its_goal":
        "config/site.yml site.morning_goal against the Morning check's name (morning.yml)",
    "test_spotlight.Gazetteer.test_every_area65_county_is_a_texas_county":
        "config/site.yml spotlight.neta65_counties: each one a Texas county",
    "test_read_media_asides.Listen.test_config_has_the_short":
        "config/site.yml site.listen.sidebar_short (deleting it hides the card)",
    "test_read_media_asides.Watch.test_config_has_the_video":
        "config/site.yml site.watch.hero_video (deleting it hides the card)",
    "test_accessibility.Phone.":
        "config/site.yml phone_access, the meeting ids and the accessibility links, as written",
    "test_r20_meeting.RealSettings.":
        "config/site.yml: the committee meeting on Google Meet, our Grapevine Meeting (1st Wednesday from Jan 6, 2027), "
        "the CityWide booth's hours and venue, the 12 guest speakers of 2027 and the Drive flyer names they find; no "
        "recurring_events key at the committee meeting's dates page (/events/series/committee-meeting/)",
    "test_r30_horizon.RealSettings.":
        "config/site.yml events_until, as written: every date through December 2028 (the end of Panel 77) — 26 committee "
        "meetings, 26 CityWide booths, 24 Grapevine Meetings (from Jan 6, 2027), 20 La Viña workshops on Nov 13, 2026 —, and every "
        "Thanksgiving through that year in La Viña's skip_dates",
    "test_r30_portfolio.RealSettings.":
        "config/site.yml drive.pinned_flyers: the committee's four pinned flyers (the Documents page's card, the "
        "Portfolio's until round 41), each pattern finding exactly its Drive file name (never a month's guest-speaker "
        "flyer)",
    "test_pwa_install.Page.test_the_help_links_in_the_settings":
        "config/site.yml links: app_help_* on Apple's and Google's help pages, the Spanish ones in Spanish",
    "test_pwa_install.Wiring.test_nothing_left_of_the_old_page_in_the_docs_settings_and_content":
        "no link to the old app page in config/, content/, docs/ or README.md",
    "test_sync_pipeline.InstagramRetention.test_the_setting_holds_two_months_of_posts":
        "config/site.yml sources.instagram.keep_per_account: two months of posts",
    "test_sync_pipeline.InstagramRetention.test_the_settings_look_up_every_kept_post_about_once_a_week":
        "config/site.yml sources.instagram: keep_per_account, recheck_per_run and recheck_per_quick_run — every kept "
        "post looked up again within about a week",
    "test_meetings.Keys.test_config_keys_are_stored_obfuscated_for_their_own_sites":
        "config/site.yml meetings.feeds: the two keyed offices, their keys obfuscated",
    "test_meetings.Settings.test_the_real_config":
        "config/site.yml meetings: the meeting type, the offices' methods and region names",
    "test_r12_u6_newcomers.RealSettings.":
        "config/site.yml: the New to AA card's aa.org links (each with its Spanish page) and our Area's offices",
    # (round 46) our listing in OIAA's meeting directory (the pages' tests use an address of their own)
    "test_r46_oiaa.RealSettings.":
        "config/site.yml meeting.oiaa_listing and how-to/settings.md (documentation): our listing in the Online Intergroup "
        "of Alcoholics Anonymous' meeting directory, its address exactly, and the guide's row for it",
    "test_r12_u5_gvr.OfficeAddresses.":
        "config/site.yml links: the Grapevine and La Viña offices' e-mail addresses (the GVR corner's Tell the office)",
    "test_editorial.LinkFinder.test_the_settings_name_la_vinas_resources_page":
        "config/site.yml sources.lavina: La Viña's resources page, where its themes document is linked",
    "test_push_modules.Table.test_each_setting_is_in_config":
        "config/site.yml: each setting scripts/ops/push_modules.py names is there",
    "test_orientation.OrientationFileTest.":
        "config/orientation.yml: six sessions, their lengths, questions, placeholders, wording and links",
    "test_orientation.OrientationFactsTest.":
        "config/orientation.yml: the facts the sessions teach",
    "test_orientation.OrientationStringsTest.test_aa_wording_of_the_sessions":
        "config/orientation.yml: no classroom word in the sessions' texts",
    "test_monthly.Strings.test_put_it_to_work_never_says_donate":
        "config/carry.yml: no donation words in the 'Put this issue to work' tips (month pages and posters), as written",
    "test_history.HistoryFileTest.":
        "config/history.yml: the milestones complete, oldest first, their wording and the official links",
    "test_expenses_page.Config.":
        "config/expenses.yml: ids, types, the standard categories, the default rate",
    "test_expenses_page.Strings.test_the_settings_tones_and_icons_have_their_words":
        "config/expenses.yml: each tone and icon of the settings has its words in src/_i18n/expenses.json",
    "test_r39_drive_media.Helper.test_the_registry":
        "config/site.yml site.media: the committee's three files as it lists them today (their keys, kinds, Drive ids, "
        "titles and sizes)",
    "test_r39_drive_media.Helper.test_the_about_videos":
        "config/site.yml site.about_videos and site.media: About's two videos, each with its Drive copy, credit, "
        "captions and length as the committee's files give them",
    "test_r39_drive_media.Captions.test_the_registry_calls_them_automatic":
        "config/site.yml site.media: La Viña's video's Spanish captions labelled as YouTube's automatic ones",
    "test_presentations_media.StreamedNeverCopied.test_the_registry_streams_from_the_drive":
        "config/site.yml site.media: every entry a Drive file, with its poster and captions files on the site, and "
        "round 39's three of their kinds (the presentations' other tests play their own: "
        "tests/fixtures/presentations-media.yml)",
    "test_presentations_media.StreamedNeverCopied.test_no_recording_is_a_file_of_the_repository":
        "every file of the repository, content/ and config/ included: no video or sound file (they stream from the Drive)",
    "test_presentations_media.MediaNotes.":
        "config/presentations and config/site.yml site.media: every video and audio slide's notes say how to play it in "
        "Google Drive's player and where to pause it (its end, as the presenter view shows it)",
    "test_presentations.PresentationFiles.test_every_deck":
        "config/presentations: every deck passes the checker",
    "test_presentations.PresentationFiles.test_the_decks":
        "config/presentations: the decks of the folder (La Viña's two Spanish ones among them), each with its own order",
    "test_presentations.PresentationFiles.test_the_grapevine_meeting_shows_the_statement_of_purpose_word_for_word":
        "config/presentations/grapevine-meeting.yml: the Statement of Purpose on its four slides word for word, with "
        "its credit line, nothing else of AA Grapevine's quoted; no deck says 'Grapevine meetings'",
    "test_presentations.PresentationFiles.test_the_newest_covers_are_on_the_slides_about_the_newest_issue":
        "config/presentations: the newest issue's cover on the four slides about the issue to hold up, and a cover "
        "slide never calls it this month's",
    "test_presentations.PresentationFiles.test_la_vinas_mailing_address_is_the_sites":
        "config/presentations and config/site.yml: La Viña's mailing address in the two orientations is links.lv_mail",
    "test_presentations_core.RealDecks.":
        "config/presentations: every text of every slide of the decks",
    "test_presentations_welcome_visit_prep_recording.TheFiles.":
        "config/presentations: the welcome for Panel 77, the booth visit, the Conference session and the recording "
        "workshop pass the checker, their versions' minutes add up exactly, notes on every slide shown, their agendas",
    "test_presentations_welcome_visit_prep_recording.TheFacts.":
        "config/presentations, config/site.yml, config/history.yml and content/events: those four decks' facts (the "
        "guest speakers' keys, the GSR/DCM orientations, the booth's codes, the Conference's blanks, the story lines)",
    "test_presentations_welcome_visit_prep_recording.TheBuild.":
        "config/presentations: the build's loader reads those four decks with no problem, a code for every QR slide",
    "test_presentations_welcome_visit_prep_recording.TheRecordingWorkshopsPage.":
        "config/presentations/recording-workshop.yml and content/events: a recording workshop's page links that deck",
    "test_presentations_price_follow_up.PriceFollowUp.":
        "config/presentations/committee-meeting.yml: the 2027 price follow-up shown from January 1 through March 31, "
        "2027, in both versions, with the prices of the day",
    "test_presentations_spanish.SpanishDecks.":
        "config/presentations: the Spanish decks (La Viña's two and the Spanish history) — their language, Spanish "
        "notes, versions, register, contacts and quotations",
    "test_presentations_spanish.SpanishBuild.":
        "config/presentations and config/site.yml: the Spanish decks as built, their facts in Spanish",
    "test_presentations_workshops.":
        "config/presentations, config/site.yml and the captions files: the workshops' videos (where they play, the "
        "parts they play), the newest issues' covers on their slides, La Viña's mailing address as links.lv_mail, the "
        "writing workshops' timing pages",
    "test_presentations_history.":
        "config/presentations and config/site.yml site.media: the history of the two magazines in English and Spanish "
        "— the checker, the versions' exact minutes, the notes' SOURCES lines, the Statements of Purpose word for "
        "word, the fact base's resolutions, the committee's videos and the newest covers as built",
    "test_presentations_chairing.":
        "config/presentations/chairing-workshop.yml: the chairing workshop — the checker, its four versions' exact "
        "minutes and timing page, SAY and SOURCES lines, its quotations word for word with their credit lines, nothing "
        "else of AA Grapevine's quoted, and no claim its fact base found unsupported",
    "test_presentations_spanish.SpanishEvents.":
        "content/events (the Fort Worth workshop of December 12, 2026) and config/presentations: a workshop held in "
        "Spanish links La Viña's Spanish deck",
    "test_r12_u9_meeting.RealDeck.":
        "config/presentations/committee-meeting.yml: its paperwork passes the checker; the notes' and the reminder's "
        "wording; what its Start next month clears and keeps",
    "test_r12_u9_meeting.Texts.":
        "config/presentations/committee-meeting.yml: the agenda e-mail, the reminder and the draft notes, word for word",
    "test_r12_u9_meeting.NextMonth.":
        "config/presentations/committee-meeting.yml: Start next month on the committee's own blanks",
    "test_orientation.HubBuild.test_no_fact_twice_on_a_card":
        "config/presentations: a deck's card says its length and versions in its head only, not in its texts",
    "test_orientation.HubBuild.test_la_vina_first_in_spanish":
        "config/presentations: a deck card's Spanish names La Viña first",
    "test_r24_no_speaker.Deck.":
        "config/site.yml meeting.speakers and config/presentations/committee-meeting.yml: the slides of November 18, "
        "2026 (no guest speaker) and January 20, 2027 (Rick W.), and the versions' notes",
    "test_r24_no_speaker.Paperwork.":
        "config/site.yml meeting.speakers and config/presentations/committee-meeting.yml: the paperwork of November 18, "
        "2026 and the version Start next month picks",
    "test_r24_no_speaker.Wording.":
        "config/orientation.yml and config/presentations: a guest speaker each month only \"from January 2027\"",
    "test_presentations_build.Facts.test_the_readme_lists_every_fallback":
        "config/presentations/README.md (the deck writers' guide): every {live:…} key with its fallback",
    # ---- data/translations: the glossary and the overrides
    "test_translate.RealGlossary.":
        "data/translations/glossary.yml and overrides.yml: they can be read, in the right form",
    "test_price_changes.Translations.":
        "data/translations/overrides.yml: the letter's Spanish title, the Drive post's own translation",
    "test_presentations_build.Facts.test_the_committees_english_for_la_vinas_theme":
        "data/translations/overrides.yml: the English the decks print beside La Viña's theme",
    "test_editorial.EnglishWords.":
        "data/translations/overrides.yml: English words for every theme of La Viña's themes document",
    "test_r13_u1_gvtopics.Spanish.":
        "data/translations/overrides.yml: Spanish words for every suggested topic Grapevine's /contribute page names",
    "test_r41_documents.CommitteeTitles.":
        "data/translations/overrides.yml and config/presentations: the committee files' titles written by hand (the "
        "Spanish ones and the Spanish decks' English ones, a deck's in the words of its own card), never the machine's "
        "\"grupo 77\", a translated street or group name",
    # ---- docs/
    "test_morning.AlarmDocs.":
        "docs/OPERATIONS.md (documentation): the section on setting up the morning alarm later",
    "test_morning.ScheduleDocs.":
        "README.md, docs/ and how-to/ (documentation): the timetables and the Disable / Enable steps name every timed "
        "workflow and its cron lines as the workflow files have them",
    "test_seo_robots.UserSite.":
        "docs/user-site (documentation): the robots.txt and index.html for NETA65/neta65.github.io, against site.url",
    "test_r43_seo.OldSite.":
        "docs/redirect-old-site (documentation): the page for the committee's first site — straight to the live address, "
        "its canonical, description, share tags and headings",
    # the committee sub-nav's Games tab (round 40)
    "test_r40_subnav.Docs.":
        "README.md, docs/, how-to/ and the READMEs in content/ (documentation): no tab of the committee sub-nav "
        "given a count (\"Photos N\"): none since November 2026",
    # Home and the committee tabs as the guides describe them (round 41)
    "test_r41_documents.Guides.":
        "README.md, how-to/ and docs/ (documentation): no guide puts the committee's Drive files on Home (no \"home "
        "tiles\" since November 2026), and the README's More on this site and every list of the committee tabs name "
        "what index.njk's moreLinks (Presentations and Games among them since round 43) and committeeNav make "
        "(Documents since round 41)",
    # the Area's e-mails on /bulletin/ (round 46)
    "test_r46_mail.Docs.":
        "config/site.yml sources.area_emails (its three settings, archive_url a Mailchimp page or \"\") and how-to/settings.md, "
        "how-to/automatic-sources.md and docs/DATA_SCHEMA.md (documentation): what the settings do, the source and its file",
    # the committee's own e-mails, its Google Group (round 64)
    "test_r64_group_mail.Docs.":
        "config/site.yml sources.group_emails (its two settings, right after the Area's) and links.google_group (a Google "
        "Group's address or \"\"); README.md, how-to/settings.md, bulletin.md, automatic-sources.md, email-and-alerts.md "
        "and automation-and-troubleshooting.md, docs/DATA_SCHEMA.md and OPERATIONS.md (documentation): what the settings "
        "do, the source and its file, the owner's questions, a week without the group, the numbers of sources and data "
        "files",
    # the games' Meetings & contact strip, required (round 44)
    "test_r44_games.Setting.test_the_settings_file_and_the_guide_say_it":
        "config/site.yml and how-to/settings.md (documentation): the games: section has its contact_optional (true or "
        "false) and the guide's section 3.14b says what it does",
    # a General Service Conference folder, "77gsc" (round 46)
    "test_r46_gsc.Docs.":
        "config/site.yml's Drive comment, how-to/ and docs/DATA_SCHEMA.md (documentation): they name the General Service "
        "Conference's folder (77gsc), its category gsc and its Documents type (?cat=gsc-77); and the 77th Conference's "
        "two files' Spanish titles written by hand in data/translations/overrides.yml",
    # the printed digest, a two-column newspaper (round 47)
    "test_r47_digest.Docs.":
        "how-to/email-and-alerts.md, how-to/pages-and-code.md, docs/OPERATIONS.md and README.md (documentation): the "
        "printed digest is a two-column newspaper (never \"one-column newsletter\") and its browser check is named",
    # "Print / save" on each bulletin post (round 47)
    "test_r47_bulletin.Docs.":
        "content/bulletin/README.md, how-to/bulletin.md and README.md (documentation): they say what Print / save "
        "does (Imprimir / guardar in the guide)",
    # (round 50) the committee's files the round's tests read — their code is tested on copies of its own
    "test_r50_events.Pass2SyncFile.":
        "content/events: the XLII Reunión's file as the owner gave it (Friday to Sunday, January 29–31, 2027, all day, "
        "its place, La Viña's calendar, its organizer, its Spanish title) while the committee keeps it; Pass2Sync tests "
        "the sync on a copy",
    "test_r50_events.Pass2Files.":
        "content/events and config/site.yml: Fort Worth's Spanish intergroup office never \"Oficina Intergrupal\" without "
        "\"Hispana\" (the Dec 22 meeting's file while the committee keeps it)",
    "test_r50_content.PriceReleaseOverrides.":
        "data/translations/overrides.yml: the 2027 price release's English and Spanish titles each the other's translation",
    "test_r50_content.FortWorthOffice.":
        "config/site.yml, content/events and the code: the office's card (meetings.feeds aaftworthhispano) and the Dec 22 "
        "meeting's Spanish words say \"Oficina Intergrupal Hispana de Fort Worth\", the old name nowhere",
    # (round 62) the settings and hand-made translations its fixes brought (the module's other classes test the code)
    "test_r62_fixes.Translations.":
        "data/translations/overrides.yml and glossary.yml: the titles, theme questions and column name read by hand are "
        "what the site gives, and the writers' places kept as names",
    "test_r62_fixes.OwnAddress.":
        "config/site.yml: the site's address is the committee's own, https://grapevine.neta65.org",
    "test_r62_fixes.YouTubeOnly.test_the_setting_names_videos":
        "config/site.yml sources.youtube.no_embed: the videos that play on YouTube only, by their 11-character ids",
}

# test id prefix → what it checks (these lists; slow: .github/workflows/gate-lists.yml runs them — on every pull
# request, on a push the Code check runs for, and every night — with GV_GATE_LISTS=1; every other run skips them)
LIST_CHECKS: dict[str, str] = {
    "test_automation.GateLists.":
        "these lists are complete: the gate's tests once more, on a copy whose committee files were edited",
}

# What the committee edits, and the documentation (paths in the repository): a test that reads one of them does not
# test the code alone. A folder ends with "/"; "*.md" = the Markdown files at the top.
COMMITTEE_FILES = ("content/", "config/", "data/translations/glossary.yml", "data/translations/overrides.yml",
                   "docs/", "how-to/", "*.md")


def left_to_the_code_check(test_id: str) -> bool:
    """True for the tests the gate leaves to the Code check: DATA_TESTS, CONTENT_TESTS and LIST_CHECKS."""
    return test_id in DATA_TESTS or any(test_id.startswith(p) for p in (*CONTENT_TESTS, *LIST_CHECKS))


def runnable(test_id: str) -> str:
    """The name unittest loads for a test id as a run reports it: a subtest's test ("m.C.test_x (lang='en')" →
    "m.C.test_x"), the class or module whose set-up failed ("setUpClass (m.C)" → "m.C", "setUpModule (m)" → "m"), the
    module that could not be imported ("unittest.loader._FailedTest.m" → "m")."""
    hook = re.fullmatch(r"(?:setUpClass|tearDownClass|setUpModule|tearDownModule) \(([\w.]+)\)", test_id)
    if hook:
        return hook.group(1)
    if test_id.startswith("unittest.loader._FailedTest."):
        return test_id[len("unittest.loader._FailedTest."):]
    return test_id.split(" ")[0]


def committee_file(path) -> str | None:
    """The repository path ("config/site.yml") of `path` — as a test opened it — when it is one of COMMITTEE_FILES,
    else None."""
    try:
        full = os.path.abspath(os.fsdecode(path))
    except (TypeError, ValueError):
        return None
    root = str(ROOT) + os.sep
    if not os.path.normcase(full).startswith(os.path.normcase(root)):
        return None
    rel = full[len(root):].replace(os.sep, "/")
    key = rel.lower() if os.name == "nt" else rel          # (Windows: names in any case, as COMMITTEE_FILES are)
    for f in COMMITTEE_FILES:
        if f == "*.md":
            if "/" not in key and key.endswith(".md"):
                return rel
        elif key.startswith(f) if f.endswith("/") else key == f:
            return rel
    return None


class Reads:
    """The committee's files (and documents) each test read, as Python's audit hook sees them open (a file the
    site's JavaScript reads in Node.js is not seen): test id → paths; a test module's name → what it read while it
    was imported or set up, outside any test."""

    def __init__(self) -> None:
        self.current: str | None = None
        self.by_test: dict[str, set[str]] = {}
        self.by_module: dict[str, set[str]] = {}

    def of(self, test_id: str) -> list[str]:
        name = runnable(test_id)                 # (a subtest, or a set-up that failed: its test, class or module)
        tests = {f for t, files in self.by_test.items() if t == name or t.startswith(name + ".") for f in files}
        return sorted(tests | self.by_module.get(name.split(".")[0], set()))


_READS: Reads | None = None       # the run being recorded (the hook below stays installed: hooks cannot be removed)
_HOOKED = False
_IN_HOOK = False


def _audit(event: str, args: tuple) -> None:
    global _IN_HOOK
    if _READS is None or _IN_HOOK or event not in ("open", "os.listdir", "os.scandir") or not args:
        return
    _IN_HOOK = True
    try:
        rel = committee_file(args[0]) if isinstance(args[0], (str, bytes, os.PathLike)) else None
        if rel:
            if _READS.current:
                _READS.by_test.setdefault(_READS.current, set()).add(rel)
            else:                                    # a module being imported, a class being set up
                f = sys._getframe(1)
                while f is not None and not os.path.basename(f.f_code.co_filename).startswith("test_"):
                    f = f.f_back
                if f is not None:
                    name = os.path.splitext(os.path.basename(f.f_code.co_filename))[0]
                    _READS.by_module.setdefault(name, set()).add(rel)
    except Exception:  # noqa: BLE001 — the record is a hint: it never fails a test
        pass
    finally:
        _IN_HOOK = False


def record_reads(reads: Reads | None) -> Reads | None:
    """Record the committee's files the tests read into `reads` (None: stop) → the record it replaces."""
    global _READS, _HOOKED
    if not _HOOKED and reads is not None:
        sys.addaudithook(_audit)
        _HOOKED = True
    previous, _READS = _READS, reads
    return previous


class _Result(unittest.TextTestResult):
    """Tells the record which test is running."""

    def startTest(self, test):
        if _READS is not None:
            _READS.current = test.id()
        super().startTest(test)

    def stopTest(self, test):
        super().stopTest(test)
        if _READS is not None:
            _READS.current = None


def each_test(suite: unittest.TestSuite) -> Iterator[unittest.TestCase]:
    """Every test of a (nested) suite, in order."""
    for t in suite:
        if isinstance(t, unittest.TestSuite):
            yield from each_test(t)
        else:
            yield t


def gate_suite(start: Path | None = None) -> tuple[unittest.TestSuite, list[str]]:
    """The tests of `start` (default: tests/; discovered as the Code check does) → (the suite without the tests
    left to the Code check, the ids left out)."""
    start = start or TESTS
    found = unittest.TestLoader().discover(str(start), top_level_dir=str(start))
    keep, left = unittest.TestSuite(), []
    for t in each_test(found):
        if left_to_the_code_check(t.id()):
            left.append(t.id())
        else:
            keep.addTest(t)
    return keep, left


def summary(result: unittest.TestResult, left: list[str], reads: Reads | None = None) -> str:
    """The run summary's lines."""
    bad = [t.id() for t, _ in result.failures + result.errors] + [t.id() for t in result.unexpectedSuccesses]
    skipped = len(result.skipped)
    lines = ["### Tests before publishing", ""]
    if bad:
        theirs = {b: reads.of(b) for b in bad} if reads else {}
        marked = [b for b in bad if theirs.get(b)]

        def line(b: str) -> str:
            files = theirs.get(b) or []
            more = f" and {len(files) - 3} more" if len(files) > 3 else ""
            return f"- `{b}`" + (f" — it read the committee's files: {', '.join(files[:3])}{more}" if files else "")
        lines += [f"**{len(bad)} of {result.testsRun} tests failed — the website was NOT published** (the live site "
                  "keeps the version before). The failing tests (the job's log says why):", "",
                  *[line(b) for b in bad[:30]]]
        if len(bad) > 30:
            lines.append(f"- … and {len(bad) - 30} more")
        lines.append("")
        if not marked:
            lines.append("None of them was seen reading the committee's own files (content/, config/, the glossary or "
                         "the overrides) or the documentation (Python's own reads are seen, not the site's JavaScript's): "
                         "most likely a change to the code broke them. Fix the change, or undo it; the next run "
                         "publishes (a fix made in tests/ starts one too).")
        else:
            lines.append(f"{len(marked)} of them read the committee's own files or the documentation (named above). If "
                         "one of those was edited since the tests last passed (the Code check went red on that push), "
                         "the edit can be what they found, not a change to the code: fix the file — or, when the test "
                         "judges that file rather than the code, leave the test to the Code check alone (list it in "
                         "CONTENT_TESTS, scripts/ops/gate_tests.py, or give it data of its own). Otherwise, and for the "
                         "others: fix the change that broke them, or undo it. The next run publishes.")
    elif not result.testsRun:
        # (as `python -m unittest` since Python 3.12: no test found is no pass)
        lines.append("**No tests were found — the website was NOT published** (the live site keeps the version "
                     "before): the tests/ folder could not be read.")
    else:
        lines.append(f"All {result.testsRun} tests passed ({skipped} skipped) — the website may be published.")
    if left:
        lines += ["", f"Left to the Code check (they judge the day's synced data, the committee's own files or the "
                      f"documentation, not the code): {len(left)}."]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m scripts.ops.gate_tests", description=__doc__.split("\n\n")[0])
    ap.add_argument("-v", "--verbose", action="store_true", help="name every test as it runs")
    a = ap.parse_args(argv)
    sys.path.insert(0, str(ROOT))
    reads = Reads()
    before = record_reads(reads)            # (a test of this script runs it inside another run: that one goes on after)
    try:
        suite, left = gate_suite()
        print(f"Running {suite.countTestCases()} tests ({len(left)} left to the Code check: they judge the day's data, "
              "the committee's own files or the documentation).", flush=True)
        result = unittest.TextTestRunner(stream=sys.stderr, verbosity=2 if a.verbose else 1, resultclass=_Result).run(suite)
    finally:
        record_reads(before)
    text = summary(result, left, reads)
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        try:
            with open(path, "a", encoding="utf-8") as f:
                f.write(text)
        except OSError:
            pass
    print(text, flush=True)
    ok = result.wasSuccessful() and result.testsRun > 0
    if not ok:
        print("::error title=Tests failed — not published::Some tests failed (or none was found), so this run does "
              "not publish the website (the live site keeps the version before). See the run summary.", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

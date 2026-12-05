---
title: Privacy policy
description: Ink & Tone collects no data. What stays on your devices, what the app never does, and your rights.
lead: The app collects no data. This page explains what stays on your devices and what this website does.
updated: 5 December 2026
---

Ink & Tone is an app for learning Chinese words on iPhone and Apple Watch. This policy covers the app, its widgets, its Apple Watch app and this website.

<div class="summary-card" markdown="1">

## The short version

**Ink & Tone does not collect any data.** Nothing you do in the app leaves your devices, except through Apple features that you choose to use, such as iCloud backup. This website sets no cookies{% if cfg.analytics_cf_token %} and counts visits without collecting any personal data{% else %} and has no analytics either{% endif %}.{% if show_form or cfg.support_email or list_mode %} If you {% if show_form or cfg.support_email %}write to us{% endif %}{% if (show_form or cfg.support_email) and list_mode %} or {% endif %}{% if list_mode %}join the launch list{% endif %}, we receive only what you send.{% endif %}

</div>

## What stays on your devices

| What | Where it is kept | Who can see it |
| --- | --- | --- |
| Your study progress: words learned, review history, streak | On your iPhone, shared with the app's own widgets | Only you |
| Your settings: word list, level, tone colours, reminder time | On your iPhone | Only you |
| Words you save from the dictionary or the reader | On your iPhone | Only you |
| Today's words and review answers on the watch | On your Apple Watch, sent to and from your own iPhone over Apple's WatchConnectivity | Only you |
| A progress file you export | Wherever you choose to save or send it | Whoever you share it with |

## What the app does not do

- It has no accounts and no sign-in.
- It makes no network requests of its own. Words, sentences, the dictionary, stroke data and the font are built into the app. The only connection is to Apple's App Store, when you look at or buy Pro.
- It has no ads, analytics, crash reporting or tracking, and no third-party code that does.
- It does not use your location, contacts, photos or microphone.
- It uses the camera only while camera lookup is open, and only after you allow it. The text in view is read on your iPhone by Apple's own text recognition. No picture is saved or sent anywhere.

## Features that use Apple services

| Feature | What happens |
| --- | --- |
| **Pronunciation** | The app uses the Chinese voice built into iOS and watchOS. Speech is made on your device. |
| **Daily reminder** | If you turn it on, the app schedules a local notification on your iPhone. Nothing is sent to a server. |
| **Backups** | Your iPhone may include the app's data in your iCloud or computer backups, as with any app. Apple's privacy policy covers those. |
| **Buying Pro** | Apple handles the payment and the subscription. The app only learns whether Pro is unlocked and, for the yearly plan, when it renews. We never see your name, Apple ID or payment details. |

## This website

This website is a set of static pages hosted by GitHub Pages, a service of GitHub, Inc. It sets no cookies{% if not cfg.analytics_cf_token %}, runs no analytics{% endif %} and serves its own fonts and images. Like any web host, GitHub may record technical data such as your IP address to keep the service secure, under [its privacy statement](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement). We cannot see those records.
{% if cfg.analytics_cf_token %}

### Visit counts

The site counts visits with [Cloudflare Web Analytics](https://www.cloudflare.com/web-analytics/), which uses no cookies, does not track you across sites and does not build a profile of you. It tells us how many people visit each page, from which kind of device and which site linked here. Cloudflare processes this on our behalf under its [privacy policy](https://www.cloudflare.com/privacypolicy/). The legal basis is our legitimate interest in knowing which pages are useful (GDPR Article 6(1)(f)).
{% endif %}

{% if show_form or cfg.support_email %}
## If you contact us {: #contact-form }
{% if show_form %}

The [contact form](../support/#contact) asks for your email address, a topic and your message, and, only if you choose to give them, your name and your iPhone model, iOS and app version. [Web3Forms](https://web3forms.com) receives the form and passes it on to our email inbox. It acts on our behalf, under [its privacy policy](https://web3forms.com/privacy). A hidden field that people leave empty and spam robots fill in helps it turn spam away.
{% endif %}
{% if cfg.support_email %}

If you email us at [{{ cfg.support_email }}](mailto:{{ cfg.support_email }}), we receive your email address and whatever you write.
{% endif %}

We use what you send only to answer you and to fix what you report. The legal basis is our legitimate interest in supporting the app and the people who use it (GDPR Article 6(1)(f)). We don't sell it, share it or use it for marketing, and writing to us never adds you to the launch list.

We keep a conversation for 12 months after our last reply, in case the problem comes back, and then delete it. Ask and we'll delete it sooner.
{% endif %}
{% if list_mode %}

## The launch list {: #launch-list }
{% if list_mode == "kit" %}

If you join the launch list, we collect your email address. [Kit](https://kit.com) stores it and sends the emails for us, under [its privacy policy](https://kit.com/privacy). Kit also records when you joined and, like most email services, can count how many emails are opened and links clicked; we look only at the totals. We use your address only to email you about Ink & Tone: on launch day, and now and then after that. We never share or sell it.

Every email has a link to unsubscribe. When you use it, the emails stop at once, and we delete your address from the list within 30 days.
{% else %}

If you join the launch list, we collect your email address. [Web3Forms](https://web3forms.com) passes it on to our email inbox, acting on our behalf under [its privacy policy](https://web3forms.com/privacy), and we add it to our list. We use it only to email you about Ink & Tone: on launch day, and now and then after that. We never share or sell it.

Every email says how to leave the list: reply to it, or use the [contact form](../support/?topic=other#contact). We then delete your address within 30 days.
{% endif %}

The legal basis is your consent (GDPR Article 6(1)(a)), which you can withdraw at any time.
{% endif %}

## Who is responsible

{{ owner }} is responsible for this policy and for the personal data it describes (the controller, in the words of the GDPR).

## Your rights

If you live in the European Union, the EEA or the United Kingdom, you can ask to see, correct or delete personal data we hold about you, and you can object to how we use it. You can also complain to your local data protection authority. Because the app itself collects nothing, these rights cover only messages you have sent us{% if list_mode %} and the email address you left for the launch list{% endif %}. {% if show_form %}To use them, write to us through the [contact form](../support/?topic=other#contact){% if cfg.support_email %} or at [{{ cfg.support_email }}](mailto:{{ cfg.support_email }}){% endif %}.{% elif cfg.support_email %}To use them, email [{{ cfg.support_email }}](mailto:{{ cfg.support_email }}).{% else %}A contact form for them will open on the [support page](../support/) before launch.{% endif %}

## Children

The app collects no data from anyone, including children.

## Deleting your data

Delete the app to remove all of its data from your iPhone and Apple Watch. You can also use **Settings › Reset all progress** in the app.

## Changes

If this policy changes, the new version will be posted on this page with a new date. We keep every earlier version; ask and we'll send it to you.

## Contact

{% if show_form %}Questions about privacy: use the [contact form](../support/?topic=other#contact){% if cfg.support_email %} or email [{{ cfg.support_email }}](mailto:{{ cfg.support_email }}){% endif %}.{% elif cfg.support_email %}Questions about privacy: email [{{ cfg.support_email }}](mailto:{{ cfg.support_email }}).{% else %}Questions about privacy: a contact form will open on the [support page](../support/) before launch.{% endif %}

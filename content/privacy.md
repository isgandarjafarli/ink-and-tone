---
title: Privacy policy
description: Ink & Tone collects no data. What stays on your devices, what this website does, and your rights.
lead: The app collects no data. Here is what stays on your devices and what this website does.
updated: 5 December 2026
---

This policy covers the Ink & Tone app for iPhone and Apple Watch, its widgets and this website.

<div class="summary-card" markdown="1">

## The short version

**Ink & Tone does not collect any data.** What you do in the app stays on your devices, unless you use an Apple feature such as iCloud backup. This website sets no cookies{% if cfg.analytics_cf_token %} and counts visits without collecting personal data{% else %} and has no analytics{% endif %}.{% if show_form or cfg.support_email or list_mode %} If you {% if show_form or cfg.support_email %}write to us{% endif %}{% if (show_form or cfg.support_email) and list_mode %} or {% endif %}{% if list_mode %}join the launch list{% endif %}, we receive only what you send.{% endif %}

</div>

## What stays on your devices

| What | Where it is kept | Who can see it |
| --- | --- | --- |
| Your progress: words learned, reviews, streak | On your iPhone, shared with the app's own widgets | Only you |
| Your settings: word list, level, tone colours, reminder time | On your iPhone | Only you |
| Words you save from the dictionary or the reader | On your iPhone | Only you |
| Today's words and review answers on the watch | On your Apple Watch, which syncs them directly with your own iPhone | Only you |
| A progress file you export | Wherever you choose to save or send it | Whoever you share it with |

## What the app never does

- It has no accounts and no sign-in.
- It doesn't go online by itself. Words, sentences, the dictionary, stroke data and the font are all built in. It only connects to Apple's App Store, when you look at or buy Pro.
- It has no ads, analytics, crash reports or tracking, and no code from other companies that does.
- It doesn't use your location, contacts, photos or microphone.
- It uses the camera only while camera lookup is open, and only after you allow it. Your iPhone reads the text itself. No picture is saved or sent anywhere.

## Features that use Apple services

| Feature | What happens |
| --- | --- |
| **Pronunciation** | The app uses the Chinese voice built into your iPhone and Apple Watch. The voice is made on your device. |
| **Daily reminder** | If you turn it on, your iPhone schedules the reminder itself. Nothing is sent anywhere. |
| **Backups** | Your iPhone may include the app's data in your iCloud or computer backups, as with any app. Apple's privacy policy covers those. |
| **Buying Pro** | Apple handles the payment and the subscription. The app only learns whether Pro is unlocked and, for the yearly plan, when it renews. We never see your name, Apple ID or payment details. |

## This website

Our web host (GitHub Pages) serves this website as plain pages. The site sets no cookies{% if not cfg.analytics_cf_token %}, has no analytics{% endif %} and loads its fonts and images from itself, not from other companies. Like any web host, it may record technical details such as your IP address to keep the service secure, under its own privacy statement. We can't see those records.
{% if cfg.analytics_cf_token %}

### Visit counts

We count visits with [Cloudflare Web Analytics](https://www.cloudflare.com/web-analytics/). It uses no cookies, doesn't follow you to other sites and doesn't build a profile of you. It tells us how many people visit each page, on which kind of device, and which site sent them. Cloudflare does this for us under its [privacy policy](https://www.cloudflare.com/privacypolicy/). The legal basis is our legitimate interest in knowing which pages are useful (GDPR Article 6(1)(f)).
{% endif %}

{% if show_form or cfg.support_email %}
## If you contact us {: #contact-form }
{% if show_form %}

The [contact form](../support/#contact) asks for your email address, a topic and your message. Your name and your iPhone model, iOS and app version are optional. [Web3Forms](https://web3forms.com) receives the form and forwards it to our inbox, acting for us under [its privacy policy](https://web3forms.com/privacy). A hidden field helps it turn away spam.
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

If you join the launch list, we collect your email address. [Kit](https://kit.com) stores it and sends our emails, under [its privacy policy](https://kit.com/privacy). Kit also records when you joined and, like most email services, counts how many emails are opened and links clicked; we look only at the totals. We use your address only to email you about Ink & Tone: on launch day, and now and then after that. We never share or sell it.

Every email has an unsubscribe link. Use it and the emails stop at once, and we delete your address within 30 days.
{% else %}

If you join the launch list, we collect your email address. [Web3Forms](https://web3forms.com) forwards it to our inbox, acting for us under [its privacy policy](https://web3forms.com/privacy), and we add it to our list. We use it only to email you about Ink & Tone: on launch day, and now and then after that. We never share or sell it.

Every email says how to leave the list: reply to it, or use the [contact form](../support/?topic=other#contact). We then delete your address within 30 days.
{% endif %}

The legal basis is your consent (GDPR Article 6(1)(a)), which you can withdraw at any time.
{% endif %}

## Who is responsible

{{ owner }} is responsible for this policy and for the personal data it describes (the "controller", in the words of the GDPR).{% if contact_md %} You can reach us {{ contact_md }}.{% endif %}

## Your rights

If you live in the European Union, the EEA or the United Kingdom, you can ask to see, correct or delete personal data we hold about you, and you can object to how we use it. You can also complain to your local data protection authority. As the app collects nothing, these rights cover only messages you have sent us{% if list_mode %} and the email address you left for the launch list{% endif %}. {% if contact_md %}To use them, write to us {{ contact_md }}.{% endif %}

## Children

The app collects no data from anyone, children included.

## Deleting your data

Delete the app to remove all of its data from your iPhone and Apple Watch. Or use **Settings › Reset all progress** in the app.

## Changes

If this policy changes, we'll post the new version here with a new date. We keep every earlier version; ask and we'll send it to you.

{% if contact_md %}
## Contact

Questions about privacy? Write to us {{ contact_md }}.
{% endif %}

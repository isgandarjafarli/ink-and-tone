---
title: Terms of use
description: The terms for the Ink & Tone app and this website: who runs them, how the app is licensed and sold, the data licences, and the limits of what we promise.
lead: The rules for using the app and this website, in plain English.
updated: 5 December 2026
---

These terms cover the Ink & Tone app for iPhone and Apple Watch, its widgets, and this website. By using them you agree to these terms.

## Who we are

Ink & Tone is made and run by {{ owner }}, referred to here as "we". {% if show_form %}You can reach us through the [contact form](../support/#contact){% if cfg.support_email %} or at [{{ cfg.support_email }}](mailto:{{ cfg.support_email }}){% endif %}.{% elif cfg.support_email %}You can reach us at [{{ cfg.support_email }}](mailto:{{ cfg.support_email }}).{% else %}A contact form will open on the [support page](../support/) before launch.{% endif %}

## The app

The app is licensed to you, not sold, under Apple's [Licensed Application End User License Agreement](https://www.apple.com/legal/internet-services/itunes/dev/stdeula/), the standard licence for apps on the App Store. That agreement and these terms apply together. If they conflict, Apple's agreement wins, except where these terms give you more rights.

## Purchases

The app is free to download. {{ cfg.free_levels }} are free with no time limit. Pro costs {{ cfg.price_year }} a year, with a free {{ cfg.trial | replace("one ", "") }} at the start, or {{ cfg.price_once }} once; the App Store shows the price for your country.

Apple sells Pro and handles payment, the free week, renewals, cancellations and refunds, under the [Apple Media Services Terms and Conditions](https://www.apple.com/legal/internet-services/itunes/). The yearly plan renews automatically until you cancel it, at least 24 hours before it renews, in the iPhone Settings app under your name › Subscriptions. Refunds are requested from Apple at [reportaproblem.apple.com](https://reportaproblem.apple.com). We never see your payment details.

## This website

You may read, link to and share this website. Please don't try to break it, overload it or get around its security. You may quote the descriptions and use the icon and screenshots in the [press kit](../press/) to write about the app. Everything else on the site, including its design, text and images, belongs to {{ owner }}.

## Data licences

The word lists, definitions, sentences, stroke data and font the app ships are published on the [Licences page](../data/). Each file is under its own licence, listed there, and that licence, not these terms, sets what you may do with it. Nothing in these terms or in Apple's licence limits your rights under those licences. In particular, you may change `parts.json`, which is under the GNU LGPL, use your version in the app, and reverse engineer the app as far as you need to debug your changes.

## No warranty

We work hard to make the app accurate and reliable, but we provide the app and this website "as is". We don't promise they will always be available or free of errors, and the meanings, pinyin, tones and stroke orders may contain mistakes. {% if show_form %}[Tell us](../support/?topic=data#contact) when you find one.{% elif cfg.support_email %}[Tell us](mailto:{{ cfg.support_email }}) when you find one.{% endif %} Ink & Tone is not affiliated with the HSK exam or its organisers, and we can't promise any exam result.

## Limits on liability

As far as the law allows, we are not responsible for indirect losses, such as lost time, lost data or missed opportunities, from using or being unable to use the app or this website. Nothing in these terms limits liability that the law does not allow us to limit, or takes away the rights you have as a consumer where you live.

## Changes

If these terms change, the new version will be posted on this page with a new date. We keep every earlier version; ask and we'll send it to you.

## Contact

{% if show_form %}Questions about these terms: use the [contact form](../support/?topic=other#contact){% if cfg.support_email %} or email [{{ cfg.support_email }}](mailto:{{ cfg.support_email }}){% endif %}.{% elif cfg.support_email %}Questions about these terms: email [{{ cfg.support_email }}](mailto:{{ cfg.support_email }}).{% else %}Questions about these terms: a contact form will open on the [support page](../support/) before launch.{% endif %}

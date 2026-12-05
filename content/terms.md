---
title: Terms of use
description: The terms for the Ink & Tone app and this website: who runs them, how the app is licensed and sold, the data licences, and the limits of what we promise.
lead: The rules for using the app and this website.
updated: 5 December 2026
---

These terms cover the Ink & Tone app for iPhone and Apple Watch, its widgets and this website. By using them, you agree to these terms.

## Who we are

{% if cfg.company %}Ink & Tone is made and run by {{ cfg.company }}, referred to here as "we".{% else %}Ink & Tone, referred to here as "we", makes and runs the app and this website.{% endif %}{% if contact_md %} You can reach us {{ contact_md }}.{% endif %}

## The app

The app is licensed to you, not sold, under Apple's standard [licence for App Store apps](https://www.apple.com/legal/internet-services/itunes/dev/stdeula/). That licence and these terms apply together. If they conflict, Apple's licence wins, except where these terms give you more rights.

## Purchases

The app is free to download, and {{ cfg.free_levels }} are free with no time limit. Pro costs {{ cfg.price_year }} a year, with a free {{ cfg.trial | replace("one ", "") }} at the start, or {{ cfg.price_once }} once. Prices include VAT, and the App Store shows the price for your country.

Apple sells Pro and handles payment, the free week, renewals, cancellations and refunds, under the [Apple Media Services Terms and Conditions](https://www.apple.com/legal/internet-services/itunes/). The yearly plan renews automatically until you cancel it. To avoid the next charge, cancel at least 24 hours before it renews, in the iPhone Settings app under your name › Subscriptions. The same applies to the free week. For a refund, ask Apple at [reportaproblem.apple.com](https://reportaproblem.apple.com). We never see your payment details.

## This website

You may read, link to and share this website. Please don't try to break it, overload it or get around its security. You may use the facts, icon and screenshots on the [press page](../press/) to write about the app. Everything else on the site, including its design, text and images, belongs to {{ owner }}.

## Data licences

The word lists, definitions, sentences, stroke data and font in the app are published on the [Licences page](../data/), each under its own licence. That licence, not these terms, sets what you may do with each file, and nothing in these terms or in Apple's licence limits it. Your rights under the GNU LGPL, including reverse engineering the app to debug changes to the character parts file, are set out on the [Licences page](../data/#parts).

## No warranty

We work hard to make the app accurate and reliable, but we provide the app and this website "as is". We don't promise they will always be available or free of errors, and the meanings, pinyin, tones and stroke orders may contain mistakes. {% if show_form %}[Tell us](../support/?topic=data#contact) when you find one.{% elif cfg.support_email %}[Tell us](mailto:{{ cfg.support_email }}) when you find one.{% endif %} We can't promise any exam result.

## Trademarks

HSK is a trademark of the Center for Language Education and Cooperation. Ink & Tone is not affiliated with or endorsed by it. Apple, iPhone and Apple Watch are trademarks of Apple Inc., registered in the U.S. and other countries and regions.

## Limits on liability

As far as the law allows, we are not responsible for indirect losses, such as lost time, lost data or missed opportunities, from using or being unable to use the app or this website. Nothing in these terms limits liability that the law does not allow us to limit, or takes away the rights you have as a consumer where you live.

## Changes

If these terms change, we'll post the new version here with a new date. We keep every earlier version; ask and we'll send it to you.

{% if contact_md %}
## Contact

Questions about these terms? Reach us {{ contact_md }}.
{% endif %}

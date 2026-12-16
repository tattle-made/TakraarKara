# DMCA takedowns: user guide

This guide explains how the DMCA takedown tool works and how to use it.

If you only want the steps, jump to [section 6](#6-step-by-step-taking-down-content-for-a-victim). If you're new, it's worth reading sections 1 to 5 first: they explain what the tool is doing behind each button, which makes the steps much easier to follow.

## Contents

1. [What the tool does](#1-what-the-tool-does)
2. [How it works behind the scenes](#2-how-it-works-behind-the-scenes)
3. [Key words used in this guide](#3-key-words-used-in-this-guide)
4. [How the tool knows who to email: Config](#4-how-the-tool-knows-who-to-email-config)
5. [Finding your way around](#5-finding-your-way-around)
6. [Step by step: taking down content for a victim](#6-step-by-step-taking-down-content-for-a-victim)
7. [Adult cases and minor cases](#7-adult-cases-and-minor-cases)
8. [Other situations you may come across](#8-other-situations-you-may-come-across)
9. [The Outbox](#9-the-outbox)
10. [Common questions](#10-common-questions)
11. [For admins: setting things up](#11-for-admins-setting-things-up)

---

## 1. What the tool does

The tool helps you send DMCA takedown emails in bulk. In short:

1. You create a **profile** for the victim and upload their documents once.
2. You open a **case** for them and paste all the links where the content has been posted.
3. The tool groups the links by website and **suggests who to email** about each website, using a list of organisations that admins have set up.
4. It **writes a takedown email** for each organisation from a standard template, with the victim's name, the links and the relevant legal clauses filled in.
5. You **check and edit** each email. Nothing is sent until you say so.
6. You **send** them all at once, with the victim's documents attached.
7. If the content isn't taken down, you can **escalate**: the tool suggests the next organisation behind that website to email, for example the company hosting it.

---

## 2. How it works behind the scenes

**One shared Google account sends everything.** An admin connects one shared Google account (an email account belonging to the organisation) to the tool, once. From then on:

- **Every email is sent from that account's Gmail.** The organisations see that address as the sender, not your personal one. The sent emails also show up in that account's Gmail **Sent** folder.
- **Every reply comes back to that account's inbox.** The tool doesn't read replies. Someone has to check that inbox, and mark the email as replied to in the tool (see [section 6.8](#68-after-sending-replies-and-escalation)).
- **Every document you upload is stored in that account's Google Drive**, in one folder. The tool keeps only a reference to the file, and fetches it from Drive when an email needs to attach it.

If the connection to Google stops working, emails can't be sent and documents can't be uploaded until an admin reconnects it. A red bar at the top of every DMCA page tells you when this happens (see [section 5](#5-finding-your-way-around)).

**Emails are sent in the background.** When you click send, the emails are put in a queue and sent one at a time, a few seconds apart. You don't need to keep the page open while they go out.

**Test mode.** In test mode, every email goes to one test address instead of the real organisation, so nothing reaches a real website by accident. Test mode is turned on and off by the developers in the tool's server settings, not from inside the app. It's on while the tool is being set up or tried out, and turned off once the tool is used for real. A yellow bar at the top of every DMCA page shows when test mode is on, and which address the emails go to instead.

---

## 3. Key words used in this guide

- **Victim profile:** one victim. It holds their name, an optional short label, and their documents (for example their ID and the cyber crime report).
- **Case:** one incident for a victim, with all the links to take down and all the emails sent about them. A victim can have more than one case.
- **Link:** a web address where the content has been posted, for example `https://photo-share.example/p/8841`.
- **Site:** the website a link is on, for example `photo-share.example`. The tool works out the site from each link.
- **Organisation:** a company or website we send emails to, for example the website's owner, a CDN like Cloudflare, a hosting company or a domain registrar. Each organisation has one or more email addresses.
- **Draft:** an email that has been written but not sent yet. You can still change it or delete it.
- **Legal grounds:** short legal clauses that can be added to an email, for example a section of the IT Rules. Admins write them; you tick which ones to include on each email.
- **Config:** the page where admins set up the organisations, their email addresses, which organisations are behind which sites, and the legal grounds. Everyone else uses what's set up there.

---

## 4. How the tool knows who to email: Config

It helps to understand what admins set up in Config, because everything the tool suggests comes from there. You'll see this information in action on the screens described in [section 6](#6-step-by-step-taking-down-content-for-a-victim); only admins can change it.

### Organisations and their email addresses

Each organisation can have one or more email addresses, and each address has a **type** that says what kind of inbox it is:

| Type | What it's for |
|---|---|
| **DMCA** | The organisation's copyright or DMCA desk. |
| **Abuse** | The abuse desk, which handles reports of harmful content. |
| **CSAM** | A desk for child sexual abuse material. |
| **General** | A general contact address, such as support or info. |

The type only decides which inbox the email goes to. The text of the email is the same whichever type is used.

### Sites and the roles of organisations

For each site, Config records which organisations are behind it, and what **role** each one plays:

| Role | What it means |
|---|---|
| **Website owner** | The people who run the website itself. |
| **CDN** | A company that delivers the website's pages and files to visitors, and often hides where the website is really hosted. Cloudflare is the most common one. |
| **Host** | The company whose servers the website runs on. |
| **Registrar** | The company the website's domain name (for example `photo-share.example`) was registered with. |

A site doesn't need all four. One organisation can also play a role for many sites; for example, Cloudflare is the CDN for a very large number of websites.

### The two suggested orders

The tool uses two orders to make its suggestions. They answer two different questions. Both are only suggestions: you can always pick something else.

**1. Who to email about a site: the role order.**

**Website owner → CDN → Host → Registrar**

For a new email, the tool suggests the first organisation in this order that the site has. Going to the website owner first is usually the quickest way to get content removed. If they don't act, **Escalate** suggests the next organisation along this order (see [section 6.8](#68-after-sending-replies-and-escalation)). If a site has no organisation for a role, that role is skipped.

**2. Which of their addresses to use: the address order.**

- **Adult cases:** DMCA → Abuse → General
- **Minor cases:** CSAM → DMCA → Abuse → General

Once an organisation is chosen, the tool suggests the first type in this order that the organisation actually has an address for.

### A worked example

The rest of this guide uses the setup below as its example. The two websites and their owners (PhotoShare and VideoHost) are made up. Cloudflare (CDN), Hetzner (host) and Namecheap (registrar) are real companies, used here only to make the example easier to follow: which addresses they have in the tool, and which sites they're linked to, depends on what's set up in Config.

| Site | Website owner | CDN | Host | Registrar |
|---|---|---|---|---|
| `photo-share.example` | PhotoShare | Cloudflare | Hetzner | Namecheap |
| `video-host.example` | VideoHost | Cloudflare | *(none)* | Namecheap |

| Organisation | Its addresses |
|---|---|
| PhotoShare | DMCA, Abuse |
| VideoHost | DMCA, General |
| Cloudflare | Abuse |
| Hetzner | Abuse, CSAM |
| Namecheap | Abuse |

With this setup:
- A new email about `photo-share.example` is suggested to **PhotoShare** (website owner), at its **DMCA** address.
- Escalating it suggests **Cloudflare** (CDN), at its **Abuse** address (the only one it has).
- Escalating again suggests **Hetzner** (host). On a minor case, the tool picks its **CSAM** address; on an adult case, its **Abuse** address.
- For `video-host.example`, escalating from Cloudflare (CDN) skips the host (there isn't one) and suggests **Namecheap** (registrar).

This is how the example looks in Config. The **Organisations** view shows each organisation with its addresses and sites:

![An organisation's card in Config, with its email addresses and sites](images/dmca-user-guide/04-config-organisation.png)

*Config, Organisations view. The highlighted card is PhotoShare, with its email addresses and sites.*

The **By site** view shows the same setup per site, in the role order:

![The By site view in Config, showing who is emailed about each site, in order](images/dmca-user-guide/04-config-by-site.png)

*Config, By site view. Each site lists its organisations in the role order, with their addresses.*

### Legal grounds

Admins also write the legal grounds in Config. Each one has a short title, a citation (for example the name and section of a law) and the clause text that goes into the email. Some are marked **ticked by default**, so they're added to every new email automatically. Some are marked **minor cases only**, so they're only offered on a minor's case.

---

## 5. Finding your way around

Open the **DMCA** tab at the top of the app. It has three pages:

- **Profiles:** the list of victim profiles. This is where you start. You can search by name, and tick **Has a case assigned to me** to see only the profiles you're working on.
- **Outbox:** every email from every case in one place, with filters. See [section 9](#9-the-outbox).
- **Config:** where the organisations and legal grounds are set up. Only admins can change it.

![The DMCA tab, with Profiles, Outbox and Config at the top](images/dmca-user-guide/05-profiles.png)

*The Profiles page. The highlighted bar at the top switches between Profiles, Outbox and Config.*

### The coloured bars at the top

Two bars can appear at the top of every DMCA page. They're there so you always know whether emails will really go out.

- **Red bar: "Google isn't connected"** (or **"The Google connection stopped working"**). The shared Google account isn't connected (see [section 2](#2-how-it-works-behind-the-scenes)), so emails can't be sent and documents can't be uploaded. You can still create profiles, cases and drafts. Ask an admin to reconnect it, then click **Check again** on the bar.
- **Yellow bar: "Test mode"**. Every email is going to the test address shown on the bar, not to the real organisations. You can safely try anything while this bar is there. Test mode is turned on and off by the developers (see [section 2](#2-how-it-works-behind-the-scenes)), so if you see this bar when you expected to send real emails, tell an admin.

If neither bar is showing, Google is connected and emails go to the real organisations.

![The red bar shown when Google isn't connected](images/dmca-user-guide/05-bar-google.png)

*The red bar, shown when the shared Google account isn't connected.*

![The yellow bar shown when test mode is on](images/dmca-user-guide/05-bar-test-mode.png)

*The yellow bar, shown when test mode is on.*

---

## 6. Step by step: taking down content for a victim

This section follows one example from start to finish: a victim called **Jane Doe**, whose photos have been posted on `photo-share.example` and `video-host.example`.

### 6.1 Create the victim's profile

1. On **Profiles**, click **New profile**.
2. Fill in:
   - **Full name:** the victim's name exactly as it should appear in the takedown emails, for example "Jane Doe". This name is used throughout the email, so check the spelling.
   - **Display name** (optional): a short label, such as initials or a code ("JD-01"). If you fill it in, the app's lists show this instead of the full name, which keeps the victim's name less visible on screen. It's never put in an email.
   - **Notes** (optional): anything useful for the team, such as how the victim got in touch. Notes are only for the team, and are never sent.
3. Click **Create profile**. The victim's profile page opens.

The profile page shows the victim's documents, their cases, and all the emails from all their cases.

![The New profile window, filled in for Jane Doe](images/dmca-user-guide/06-new-profile.png)

*The New profile window, filled in for Jane Doe.*

![Jane Doe's profile page, with Documents, Cases and all emails for this person](images/dmca-user-guide/06-profile-page.png)

*Jane Doe's profile page: her documents, her cases, and all the emails from her cases.*

### 6.2 Upload the victim's documents

Organisations usually want proof before they remove content, so most takedown emails have documents attached: for example the victim's ID and the cyber crime report filed with the police.

1. On the profile page, go to **Documents**.
2. Pick the document type: **Cyber crime report**, **Government ID**, **Age proof** or **Other document**.
3. Click **Add files** and choose one or more files. Each file can be up to 18 MB.

Things to know:
- **Upload each document once.** It's then available to attach to any email, in any of this victim's cases. You don't need to upload it again for each email.
- **Uploading doesn't attach it to anything.** On each email, you choose which documents to attach (see [section 6.6](#66-check-and-edit-each-draft)). Nothing is attached unless you tick it.
- **The files are stored in the shared Google Drive** (see [section 2](#2-how-it-works-behind-the-scenes)). You can download a document again from the profile page, with the download icon next to it.
- **Documents can't be deleted** from the tool, so that the record of what was attached to sent emails stays complete. If you upload the wrong file, upload the right one and simply don't tick the wrong one on any email.

![The Documents section of a profile, with the document type and Add files](images/dmca-user-guide/06-documents.png)

*The Documents section of a profile. The highlighted controls pick the document type and upload files.*

### 6.3 Open a case

1. On the profile page, click **New case**.
2. Give it a short **Case title** that describes the incident, for example "Photos shared without consent – Dec 2026".
3. If the victim is under 18, tick **The person is a minor (under 18)**. This changes the emails in several ways, explained in [section 7](#7-adult-cases-and-minor-cases). In short:
   - The subject starts with **CSAM/DMCA** instead of **DMCA**.
   - The email gets one extra paragraph citing the POCSO Act and stating that the child's age proof is attached.
   - The tool prefers the organisations' **CSAM** addresses.
   - Legal grounds marked **minor cases only** can be added to the emails.

   Remember to also upload the child's **Age proof** to the profile, because the extra paragraph says it's attached.
4. Click **Create case**. The case page opens.

On minor cases, a **Minor** label appears next to the title.

**Assigned to**, at the top of the case page, is only there to help you filter. A new case is assigned to whoever creates it. When there are many cases and emails, you can use **Has a case assigned to me** on Profiles and **From cases assigned to me** in the Outbox to see just your own. It doesn't track anything or limit who can work on a case: anyone can open any case, and anyone can change who it's assigned to at any time, or set it to **Nobody**.

![The New case page, with the minor tick](images/dmca-user-guide/06-new-case.png)

*The New case page. The highlighted tick marks the case as a minor's.*

![The case page, with Assigned to at the top](images/dmca-user-guide/06-case-header.png)

*The top of the case page. Assigned to is highlighted at the top right.*

### 6.4 Add the links

A case keeps one list of every link to be taken down for it. Adding links saves them to this list. It doesn't email anyone or create any drafts by itself: the links wait on the case until you choose who to email about them, on the next screen. Because the list is kept, you can always come back to the case later, see which links have been emailed and which haven't, and draft emails for the rest.

1. On the case page, click **Add links**.
2. Paste all the links where the content has been posted. You can put one per line, or separate them with spaces or commas. Links from different sites can be pasted together.
3. Click **Add links**.

![The Add links box with three links pasted](images/dmca-user-guide/06-add-links.png)

*The case page with the Add links box open. The highlighted button at the bottom opens the box; the one inside the box saves the links.*

The tool reads what you pasted and reports what it did with it:
- **New links added to the case:** links it saved.
- **Already in this case:** links the case already had. They aren't saved a second time, but they still go on to the next screen, so you can email them again if you want to (for example, to send a reminder). The note shown under them ("They may already be in other emails…", see the image below) is the same every time: since the link was already in the case, it may have been used in an earlier email.
- **Not a link, skipped:** text that doesn't look like a web address, for example a typo. Check these and paste them again if needed.

![The result after pasting a link that was already in the case and a word that isn't a link](images/dmca-user-guide/06-paste-result.png)

*The result of a second paste: one link was already in the case, and "gallery" isn't a link. The review table below still offers the existing link.*

The tool works out the site of each link from its domain name, dropping a leading `www.`. So `https://www.photo-share.example/p/8841` belongs to the site `photo-share.example`. Other parts of the domain are kept: `media.photo-share.example` is treated as a different site.

**The Links list.** All the case's links are listed under **Links** on the case page, grouped by site. Next to each link it says how many emails it's in (drafts and sent), or **not emailed yet**. The **Draft emails** button above the list shows how many links haven't been emailed yet, and opens the next screen for just those links.

**Removing a link.** The × next to a link removes it from the case, and also takes it out of any drafts it's in. Use this for links added by mistake. Links that are in an email that has been sent (or is being sent) have no ×, and can't be removed, because they're part of the record of what was sent.

![The Links section of the case page](images/dmca-user-guide/06-links-list.png)

*The Links section of the case page. Each link shows how many emails it's in, or "not emailed yet". The highlighted Draft emails button opens the next screen for the links not emailed yet.*

### 6.5 Choose who to email and create the drafts

Right after you add links, the same box on the case page shows a table where you decide who gets an email about each site. This guide calls it the **Who to email** screen. The same table also opens when you click **Draft emails** on the case page (where it's titled **Who to email**), and when you click **Escalate** on a sent email (where it's titled **Escalate**).

After adding links, this screen opens by itself. If you close it with **Not now**, nothing is lost: the links stay on the case, and you can open the screen again at any time with **Draft emails**. Note that **Draft emails** only offers links that aren't in any email yet.

The screen has one row per site, and four columns:

- **Site:** the site and its links.
  - If the site isn't set up in Config, it shows a yellow **Not in Config** label, and nobody is filled in.
- **Send to:** the organisation to email about this site.
  - The tool fills in the first organisation in the role order (website owner → CDN → host → registrar) that the site has in Config.
  - To pick someone else, open the list. It shows the organisations **On this site** first, with their role in brackets, and then **Everyone** else in Config.
  - If a site has more than one organisation for the same role (for example two hosts), the tool suggests one of them. All of them are listed under **On this site**, so you can pick a different one.
  - If you leave it empty, no email is created for that site. Its links stay on the case as **not emailed yet**, and you can come back to them later with **Draft emails** on the case page.
- **Address:** which of the organisation's addresses to use: DMCA, Abuse, CSAM or General. The tool picks one using the address order: DMCA → Abuse → General on adult cases, and CSAM → DMCA → Abuse → General on minor cases (see [section 4](#the-two-suggested-orders)). The list only shows the types that organisation has, and the actual address is shown underneath.
- **Draft:** whether to write a **New email**, or to add these links to an email that's already waiting as a draft. This is explained in [section 8](#adding-more-links-to-an-existing-draft). On a case with no drafts yet, it always says **New email**.

Below the table, the tool tells you what will happen, for example "This will create 2 new drafts". After checking each row, click **Create drafts**. Or click **Not now** to leave the links on the case without creating any emails.

**How the links are grouped into emails.** The tool creates one email per organisation and address. If two sites are sent to the **same** organisation at the **same** address, their links go into **one** email, which lists the links of each site under its name. For example, if you choose Cloudflare (the CDN of both sites) for both `photo-share.example` and `video-host.example`, Cloudflare gets one email covering both sites, not two.

**What goes into each new draft automatically:**
- The To address, from the row's organisation and address.
- A subject listing the sites in the email, for example "DMCA Takedown Request – photo-share.example".
- The body, written from the standard template (see [section 7](#7-adult-cases-and-minor-cases) for a full example).
- The legal grounds marked **ticked by default** in Config. On adult cases, the ones marked **minor cases only** are left out.
- **No attachments.** You choose them on each email in the next step.

In Jane Doe's case, the screen suggests PhotoShare (website owner, DMCA address) for `photo-share.example` and VideoHost (website owner, DMCA address) for `video-host.example`. Clicking **Create drafts** creates two drafts.

![The Who to email screen for Jane Doe's two sites](images/dmca-user-guide/06-who-to-email.png)

*The Who to email screen right after adding Jane Doe's links. The highlighted Send to column shows the suggested organisation for each site.*

![The Send to list open](images/dmca-user-guide/06-send-to-list.png)

*The Send to list opened: the organisations On this site come first, with their roles, then Everyone else in Config.*

### 6.6 Check and edit each draft

The new drafts are listed under **Emails** on the case page. Each row shows the subject, the organisation and address it's going to, how many links it has, and its status. Click **Edit** on a draft to open it underneath its row.

![The Emails list on the case page, with two drafts](images/dmca-user-guide/06-emails-list.png)

*The Emails list on the case page, with Jane Doe's two new drafts. The highlighted Edit opens a draft underneath its row.*

The left side shows the email preview as it will be sent:
- **From:** the shared Google account. This can't be changed.
- **To:** the organisation and address. You can switch to any other address of the same organisation. If the organisation has more than one address of the same type, the draft starts with the one added first, and you can switch to any of the others here. To send to a different organisation, delete this draft and create a new one from the **Who to email** screen.
- **Subject:** you can change it.
- **Email body:** the full text of the email. You can type in it. See "How the email body works" below.

The right side lists what's included in the email:
- **Links:** the links in this email. The × next to a link takes it out of this email. The link stays on the case and shows as **not emailed yet**, so you can put it in another email later.
- **Legal grounds:** tick or untick the clauses to include. The ones marked **ticked by default** are already ticked. Each ticked clause is added to the body.
- **Attachments:** the documents from the victim's profile. Tick the ones to attach to this email. Nothing is ticked at first, so remember to tick them.

Ticks save straight away. Changes to the subject and the body are saved when you click **Save changes**. **Delete draft** removes the email; its links stay on the case.

![A draft open in the editor](images/dmca-user-guide/06-editor.png)

*A draft open in the editor. On the left, the email as it will be sent; on the right, its links, legal grounds and attachments.*

**How the email body works.** At first, the body isn't stored as fixed text: the tool writes it from the template every time it's shown, using the email's current links and legal grounds. So when you tick a legal ground or remove a link, the body updates on its own.

When you type in the body and click **Save changes**, your text is kept exactly as you wrote it. A yellow note then says the body was **Edited by hand**, and from then on, ticking legal grounds or removing links **no longer changes the text**, because the tool won't overwrite your writing. If you change the legal grounds or links after editing, update the text yourself, or click **Reset to template**, which throws away your changes and goes back to the generated text.

**Tip:** set the links and legal grounds first, and edit the text last. That way the generated text already includes them, and you don't have to update your edits by hand.

![The Edited by hand note with Reset to template](images/dmca-user-guide/06-edited-by-hand.png)

*A body that was edited by hand. The highlighted note says ticking clauses won't change the text, and Reset to template brings back the generated text.*

### 6.7 Send the emails

You can send emails from the case page, the profile page or the Outbox.

1. Tick the drafts you want to send. The box at the top of the list ticks all the drafts.
2. Click **Send selected**.
3. A window opens, titled **Send N emails?**, listing each email with its address and number of attachments. Check it:
   - If an email has **no To address**, it can't be sent. Close the window and fix it first.
   - If an email has **no attachments**, you're warned, but you can still send it.
4. Click **Send now**.

![Drafts ticked, with Send selected](images/dmca-user-guide/06-select-and-send.png)

*The highlighted box at the top ticks all the drafts, and Send selected opens the window below.*

![The Send N emails? window](images/dmca-user-guide/06-send-window.png)

*The Send N emails? window. It lists each email with its links and attachments, and warns that one email has no attachments.*

The emails are sent one by one, a few seconds apart, so a large batch takes a few minutes. You can leave the page. The status of each email updates on its own:

| Status | What it means |
|---|---|
| **Draft** | Not sent yet. You can still change or delete it. |
| **Queued** | Waiting its turn to be sent. |
| **Sending** | Being sent right now. |
| **Sent** | Sent from the shared Gmail account, with the date and time shown underneath. It can't be changed any more. |
| **Failed** | It couldn't be sent, even after trying again automatically a few times. The reason is shown underneath. Click **Retry** to try again. |

Once an email is sent, the tool keeps an exact copy of what was sent: the text, the address and the organisation's name. Even if Config changes later, the sent email shows what really went out. Click **View** on a sent email to see it.

![Emails with the Queued, Sending, Sent and Failed statuses](images/dmca-user-guide/06-statuses.png)

*Emails in each status: Queued, Sending, Sent (with the date and time) and Failed (with the reason and a Retry button).*

### 6.8 After sending: replies and escalation

Replies arrive in the shared Gmail account's inbox, not in the tool. Each sent email in the tool has two extra things to help you follow up.

**Got a reply.** When the organisation replies (check the shared inbox), tick **Got a reply** on that email. This lets the rest of the team see it's been answered. You can untick it if you ticked it by mistake. Any further conversation with that organisation happens in Gmail.

**No reply · 48h+.** This yellow label appears on its own when an email was sent more than 48 hours ago and **Got a reply** isn't ticked. It doesn't do anything by itself; it's a reminder that the email may need following up, either with a reminder or by escalating. The case page also shows, next to the case title, how many of its emails have this label.

**Escalate.** If the content is still up, click **Escalate** on the sent email. The **Who to email** screen opens again on the case page, titled **Escalate** (the same table as in [section 6.5](#65-choose-who-to-email-and-create-the-drafts)), with that email's links, and for each site it suggests the **next** organisation in the role order (website owner → CDN → host → registrar). For example, for Jane Doe's email to PhotoShare (website owner), it suggests Cloudflare (CDN). If the email went to a site's registrar, the last role, there's nobody further to suggest.

Everything on the screen can still be changed. Click **Create drafts** to create the new emails, then check and send them as before. The original sent email isn't changed.

**Sending a reminder to the same organisation.** On the escalation screen, pick the same organisation again in **Send to**. A new draft is created for the same links, which you can edit (for example, to add "This is a reminder") and send. To follow up on only some of the email's links, see [Emailing the same link again](#emailing-the-same-link-again).

**Got a reply** and **Escalate** are independent: a reply doesn't always mean the content was removed, so you may still need to escalate after getting one.

![Sent emails with Got a reply, No reply · 48h+ and Escalate](images/dmca-user-guide/06-after-sending.png)

*Two sent emails. VideoHost has Got a reply ticked; PhotoShare shows the No reply · 48h+ label and the Escalate button (all highlighted). The count next to the case title shows how many of the case's emails have no reply after 48 hours.*

![The escalation screen suggesting Cloudflare (CDN)](images/dmca-user-guide/06-escalate.png)

*Escalating the email to PhotoShare (website owner). The next organisation for the site, Cloudflare (CDN), is filled in under Send to, and can be changed.*

---

## 7. Adult cases and minor cases

Both kinds of case use the same template. A minor case changes four things:

| | Adult case | Minor case |
|---|---|---|
| **Subject** | `DMCA Takedown Request – …` | `CSAM/DMCA Takedown Request – …` |
| **Email body** | The standard template | The standard template, plus one extra paragraph (shown below) |
| **Suggested address** | DMCA → Abuse → General | CSAM → DMCA → Abuse → General |
| **Legal grounds offered** | All except those marked **minor cases only** | All, including those marked **minor cases only** |

Whether a case is a minor case is chosen when the case is created (see [section 6.3](#63-open-a-case)). Minor cases show a **Minor** label on the case page and on the profile page.

### The subject

The subject lists the sites in the email: up to three, then "+N more" for the rest. For example:
- `DMCA Takedown Request – photo-share.example`
- `DMCA Takedown Request – a.example, b.example, c.example +2 more`
- `CSAM/DMCA Takedown Request – photo-share.example` (on a minor case)

### A sample email (adult case)

The email text is the template provided by the Rati team, used word for word.

This is the email the tool writes for Jane Doe to PhotoShare (website owner), with two links and one legal ground ticked. The parts that change from email to email are in **bold**: the victim's name, the sites, the links, the organisation's name and the legal grounds. The legal ground shown here is only an example; the real ones are set up by admins.

> Hi,
>
> This letter serves as official notification of copyright infringement pursuant to the Digital Millennium Copyright Act ("DMCA") 17 U.S.C. § 512(c)(3) for materials on **photo-share.example**
>
> **Jane Doe** is the exclusive rights holder of the following copyrighted material that is posted without authorization on your website at the following link:<br>
> **https://photo-share.example/p/8841**<br>
> **https://photo-share.example/p/8842**
>
> The uploaded content is the possession of **Jane Doe** and the video has been uploaded without her consent.
>
> Upon receipt of this notice, **Jane Doe** requests that you expeditiously remove or disable access to the materials identified above as being the subject of infringement.
>
> **Jane Doe** is providing this notice in good faith and with the reasonable belief that their rights as the exclusive rights holder are being infringed.
>
> Under penalty of perjury, **Jane Doe** certifies that the information contained in this notification is both true and accurate and that they are the owner of the copyrighted material identified above.
>
> This incident unequivocally breaches **PhotoShare**'s copyright infringement policy, along with the following:<br>
> **- IT Rules 2021, Rule 3(2)(b): (the clause text written in Config)**
>
> Furthermore, the unauthorized dissemination of non-consensual intimate material flagrantly violates Indian laws, including the Bharatiya Nayaya Sanhita 2023 and the Information Technology (IT) Act, 2000. These laws categorically prohibit and criminalize the publishing and transmission of such material, making this a punishable offense. A cybercrime report has been filed.
>
> We implore you to take swift and decisive action to remove this content from your platform immediately. Failure to act promptly not only exacerbates the victim's trauma but also undermines your commitment to uphold the principles of the DMCA and relevant intellectual property laws.
>
> If you wish to discuss the matter further, please reply to this email.
>
> We appreciate your prompt attention to this matter.

A few details:
- **If no legal grounds are ticked,** that paragraph ends after "copyright infringement policy." and no clauses are listed.
- **If the email covers several sites,** the opening line lists all of them, and the links are grouped under each site's name, like this:
  > photo-share.example:<br>
  > &nbsp;&nbsp;https://photo-share.example/p/8841<br>
  > video-host.example:<br>
  > &nbsp;&nbsp;https://video-host.example/v/5521
- **Attachments aren't mentioned in the text.** They're attached to the email as files.

### What changes on a minor case

On a minor case, the same email has the subject `CSAM/DMCA Takedown Request – photo-share.example`, and this extra paragraph is added just before "We implore you…":

> It also goes against the guidelines of the Indian POCSO Act, 2012 and the Information Technology (IT) Act, 2000, and Bhartiya Nyay Samhita 2023 for publishing, transmitting or viewing child sexual abuse and exploitation material online and is a punishable offence. The child's age proof has been verified as well and attached herewith.

Because this paragraph says the age proof is attached, make sure you tick the **Age proof** document on every email in a minor case.

The legal grounds marked **minor cases only** also appear in the **Legal grounds** list on the email, and any of them that are also marked **ticked by default** are already ticked on new drafts.

![A draft on a minor case](images/dmca-user-guide/07-minor-draft.png)

*A draft on a minor's case. Highlighted: the Minor label, the CSAM/DMCA subject, the extra paragraph in the body, the two minor-only legal grounds (ticked by default here) and the Age proof document.*

---

## 8. Other situations you may come across

### A site isn't in Config

On the **Who to email** screen, the site shows a yellow **Not in Config** label and **Send to** is empty. This means no admin has set up the organisations behind this site yet. You can:
- **Pick an organisation yourself** from the **Everyone** list, if you know who to contact and they're already in Config.
- **Leave it empty for now.** The links stay on the case as **not emailed yet**. Ask an admin to add the site to Config, then click **Draft emails** on the case page.

![A site marked Not in Config on the Who to email screen](images/dmca-user-guide/08-not-in-config.png)

*A site that isn't in Config: the highlighted Not in Config label, and nobody filled in under Send to.*

If the organisation you need isn't in Config at all, an admin has to add it (with an email address) before you can email it. You can't type in an email address yourself.

### An organisation has no email address

If you pick an organisation that has no email address in Config, the screen says "No email address in Config. Add one before sending." The draft can still be created, but it can't be sent until an admin adds an address and you pick it in the draft's **To** field.

### Adding more links to an existing draft

If you add more links to a case while some of its emails are still drafts, the **Draft** column on the **Who to email** screen lets you choose between:
- **New email:** a separate email, as usual.
- **Add to draft:** put the new links into the draft that's already going to the same organisation and address. The list shows each draft's address and first link, so you can tell them apart.

![The Draft column offering Add to draft](images/dmca-user-guide/06-paste-result.png)

*The Draft column (right) offering Add to draft for an existing draft, with a note that the link is already in it.*

Things to know:
- If some of the links are already in that draft, they aren't added twice. The screen tells you how many are already there.
- If that draft's body was **edited by hand**, adding links **resets it to the template** so the new links appear in it, and your edits are lost. The screen warns you about this before you create the drafts.
- Adding links to a case never changes a draft by itself. New links only go into a draft when you choose **Add to draft** on this screen.

### Emailing the same link again

The tool never stops you from emailing a link more than once. This is useful for reminders, and for sending the same links to several organisations. There are two ways to do it:
- **Paste the links again** with **Add links**. They're shown as **Already in this case**, but you can still create drafts for them.
- **Escalate** a sent email, and pick whoever you want in **Send to**, including the same organisation again (for a reminder).

**Emailing only some of an email's links.** For example, an email had 3 links, and 2 of them have been taken down. To follow up on just the one that's still up, paste only that link again with **Add links**, or **Escalate** the email and then remove the other two links from the new draft with ×. The full steps are in [Common questions](#10-common-questions).

### An email failed

The reason is shown under **Failed**. Common causes:
- **Google isn't connected,** or the connection stopped working. The red bar is also showing. Ask an admin to reconnect it, then click **Retry**.
- **A temporary problem** with Gmail or the internet. The tool already tries a few times on its own before marking an email as failed. Click **Retry** to try again later.

### Test mode is on

Test mode is a safety switch for trying the tool out without emailing anyone real. While it's on, the yellow bar is shown on every DMCA page, and the **Send N emails?** window repeats it.

Everything in the tool works as normal: you create profiles, cases and drafts, and send them, in exactly the same way. The only difference is where the emails go. Each one is sent to the test address shown on the bar instead of the organisation's address, and its subject starts with `[TEST → the real address]`, so whoever reads the test inbox can see who it would have gone to. The rest of the email (the body and the attachments) is exactly what the organisation would have received.

Inside the tool, the email still shows the organisation's real address, and its status still becomes **Sent**. So remember that while test mode is on, **nothing has reached the real organisations**. Emails sent during test mode aren't sent again when test mode is turned off; to email the real organisations, they have to be drafted and sent again.

---

## 9. The Outbox

The **Outbox** lists every email from every case, so you don't have to open each case to find your work.

- **Tabs** at the top show **All** emails, or only **Drafts**, **Sending**, **Sent**, **Failed** or **No reply · 48h+**.
- **Filter by person** shows only one victim's emails.
- **From cases assigned to me** shows only the emails from your cases.

You can do everything here that you can do on a case page: edit and send drafts, retry failed emails, tick **Got a reply** and **Escalate**. Escalating takes you to that email's case page.

![The Outbox](images/dmca-user-guide/09-outbox.png)

*The Outbox. The highlighted tabs pick which emails to show, and the filters on the right narrow it to your cases or to one person.*

![The Outbox with the No reply · 48h+ tab open](images/dmca-user-guide/09-outbox-no-reply.png)

*The No reply · 48h+ tab with From cases assigned to me ticked: your sent emails with no reply after 48 hours.*

---

## 10. Common questions

**Do I need to keep the page open while emails are sending?**
No. They're sent in the background, and their status is up to date whenever you come back.

**Can I change an email after it's sent?**
No. A sent email is final, and the tool keeps an exact copy of it. To correct something, send a new email: paste the links again or use **Escalate**, and pick the same organisation.

**Can I email the same organisation again?**
Yes, for example to send a reminder. Paste the links again, or click **Escalate** on the sent email, and pick the same organisation in **Send to**. To follow up on only some of the links, see the next question.

**An email had several links and only some were taken down. How do I follow up on the rest?**
Say you emailed PhotoShare (website owner) about 3 links, and 2 of them have since been taken down. You now want to send a reminder, or escalate, for just the one that's still up. There are two ways:

1. **Paste just that link again** (the recommended way, as it's the simplest). On the case page, click **Add links** and paste only the link that's still up. It's shown as **Already in this case**, and the **Who to email** screen opens with just that link. Pick PhotoShare again to send a reminder, or the next organisation, for example Cloudflare (CDN), to escalate. Click **Create drafts**, then check and send the new draft as usual.
2. **Escalate, then remove the other links.** Click **Escalate** on the sent email. The screen opens with all 3 links. Create the draft, open it, and take the 2 links that are already down out of it with ×. They stay on the case; they just aren't in this email.

**Draft emails** on the case page won't help here, because it only offers links that haven't been in any email yet.

**Can I type my own To address?**
No. The To address is always one of the organisation's addresses in Config. This keeps the addresses checked and in one place. If an address is missing or wrong, ask an admin to fix it in Config.

**Can I delete a profile, a case or a document?**
Not at the moment. Drafts can be deleted, and links can be removed as long as they aren't in a sent email.

**I ticked a legal ground but the email text didn't change.**
The body was probably edited by hand (there's a yellow **Edited by hand** note). Once the body has been edited by hand, the tool doesn't change it any more, so ticking or unticking legal grounds has no effect on the text. You can either add or remove the clause in the text yourself, or reset the body.

The recommended way is to reset: click **Reset to template**, and the body goes back to the text generated by the tool. From then on, ticking and unticking legal grounds updates the text again, so you can easily add or remove clauses, in the same format as the rest of the email. Once the clauses are right, make your own edits again.

Resetting throws away your earlier edits, so copy anything you want to keep before you click it.

**Where do I see the replies?**
In the shared Google account's Gmail inbox. The tool doesn't read replies; tick **Got a reply** on the email when one comes in.

**Who can see my cases?**
Everyone using the tool can see all profiles, cases and emails. **Assigned to** only helps you filter your own cases in the lists; it doesn't limit who can open or work on a case.

---

## 11. For admins: setting things up

Admins see the **Config** page with three parts: the Google account, the organisations, and the legal grounds. What each of these means is explained in [section 4](#4-how-the-tool-knows-who-to-email-config); this section covers how to set them up.

### The Google account

This is the shared account that every email is sent from and every document is stored in (see [section 2](#2-how-it-works-behind-the-scenes)).

- **Connect Google:** sign in with the shared account and allow the tool to send emails and store files in its Drive. The card then shows the connected account.
- **Reconnect:** if the red bar says "The Google connection stopped working" (for example because the account's access was removed), click **Reconnect** and sign in again. Failed emails can then be retried.
- **Disconnect:** stops all sending and uploads until the account is connected again.

![The Google account card in Config](images/dmca-user-guide/11-google-card.png)

*The Google account card at the top of Config, showing the connected shared account.*

### Organisations, addresses and sites

The **Organisations** view lists each organisation with its email addresses and the sites it plays a role for. The **By site** view shows the same information per site, in the role order (website owner → CDN → host → registrar).

- **New organisation:** enter its name, and optional notes for the team. Names must be unique, ignoring capital letters and extra spaces: "Namecheap" and "namecheap" count as the same organisation.
- **Add an email address:** on the organisation's card, pick the type (DMCA, Abuse, CSAM or General), type the address and click **Add**. An organisation can have several addresses, including several of the same type; in that case, the one added first is used by default, and users can switch to any of the others in the draft's **To** field. The same address can't be added twice with the same type.
- **Add a site:** on the organisation's card, type the site's domain (for example `photo-share.example`, without `https://` or `www.`), pick the organisation's role for that site (Website owner, CDN, Host or Registrar) and click **Add**. A site can have several organisations, and more than one per role. If a site has more than one organisation for the same role, the tool suggests one of them, and users can pick any of the others.

The tool matches links to sites by their exact domain name. A link on `media.photo-share.example` won't match `photo-share.example`; add the subdomain as its own site if it's needed.

Changing or deleting something in Config doesn't change emails that were already sent.

![An organisation's card in Config](images/dmca-user-guide/04-config-organisation.png)

*Config, Organisations view. The highlighted card is PhotoShare, with its email addresses and sites.*

![The By site view in Config](images/dmca-user-guide/04-config-by-site.png)

*Config, By site view. Each site lists its organisations in the role order, with their addresses.*

### Importing from a spreadsheet

To add many organisations, addresses and sites at once, click **Import** and choose an Excel (`.xlsx`) file with two tabs. The **Import** window also explains the file format, so you can check it there while preparing the file.

| Tab | Columns | Each row adds |
|---|---|---|
| **Emails** | organization, email, type | One email address for an organisation. If the organisation doesn't exist yet, it's created. |
| **Domains** | domain, role, organization | One site, with the organisation's role for it. The organisation must already be in Config, or be in the Emails tab of the same file. |

- Both tabs must be there, with these column names in the first row. This applies even if you only want to add emails, or only domains: the other tab must still be there with its column names, and can be left without any rows. The names of the tabs and columns aren't case sensitive, and the columns can be in any order.
- The **type** is one of dmca, abuse, csam or general. The **role** is one of website_owner, cdn, host or registrar.

Before anything is saved, a preview shows what will happen to every row:
- **New:** it will be added. Organisations that aren't in Config yet are marked **(new)**.
- **Already in Config:** nothing changes for this row.
- **Error:** it can't be added, with the reason, for example a missing value or an unknown type.
- **Skipped:** you unticked it, so it won't be added.

Untick any new rows you don't want, then click **Import**. The import only ever adds: it never changes or removes anything that's already in Config.

![The import preview](images/dmca-user-guide/11-import-preview.png)

*The import preview for a small example file. Each row shows what will happen to it: new (ticked), already in Config, or an error with the reason. "(new)" marks an organisation that isn't in Config yet.*

### Legal grounds

Click **New legal ground** to add one. Each has:
- a **title:** a short name, shown in the **Legal grounds** list on each email
- a **citation:** the law and section, for example "IT Rules 2021, Rule 3(2)(b)"
- the **clause text:** the sentence that goes into the email, after the citation

And two options:
- **Ticked by default:** the clause is ticked on every new draft. Users can still untick it.
- **Minor cases only:** the clause is only offered on minor cases.

**Turn off** hides a legal ground from new emails without deleting it, so emails that already used it keep it. **Turn on** brings it back.

![The Legal grounds section of Config](images/dmca-user-guide/11-legal-grounds.png)

*The Legal grounds section. Highlighted: New legal ground, the Ticked by default and Minor cases only labels, and a clause that's turned off, with Turn on.*

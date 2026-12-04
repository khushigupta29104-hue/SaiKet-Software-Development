# Inkwell – Blog Management Application
**Task 3, SaiKet Software Development Internship**

## Project overview
Inkwell is a complete blog management web app built with HTML5, CSS3 and vanilla JavaScript. It needs **no external dataset, no backend and no paid API or API key**, and it deploys directly to GitHub Pages.

## Project objective
Let anyone create, read, edit, delete, search, categorise and track blog posts with a simple, accessible interface.

## Features
- Home page with hero search, category shortcuts, featured and latest posts
- Explore, My Blogs, Featured Posts, Dashboard and About sections
- Create and edit with validation, cover upload (auto-compressed) or image URL, live preview
- Search by title, description and content, with a friendly empty state
- Filter by 10 categories; sort by latest, oldest, most liked or A–Z
- Likes: one per browser, click again to undo; counts update instantly
- Feature or unfeature posts; reading-time estimate on every post
- Dashboard: total posts, likes, categories, featured posts, recent posts, posts by category
- Dark and light theme (remembered), responsive layout, keyboard focus styles
- Confirmation dialog before deleting; toast messages for every action
- 10 editable demo posts on first launch

## Technologies used
HTML5, CSS3, vanilla JavaScript, Browser Local Storage, Font Awesome 6 and Google Fonts (both loaded from CDNs, so an internet connection is needed for icons and fonts only).

## Project folder structure
```
Task_3_Blog_App/
├── index.html          Home, Explore, My Blogs, Featured, Dashboard, About
├── create.html         Create and edit editor
├── blog-details.html   Single post view
├── style.css           Main styles and themes
├── responsive.css      Tablet and mobile styles
├── js/
│   ├── storage.js      Safe Local Storage, demo data, image compression
│   ├── blog.js         Cards, search, sort, like, delete, feature
│   ├── dashboard.js    Dashboard statistics
│   └── app.js          Navigation, theme, routing, page logic
├── assets/ (images, icons)
├── screenshots/
├── README.md
└── .gitignore
```

## Installation and how to run locally
1. Unzip the project.
2. Double-click `index.html`, or serve the folder (for example `python -m http.server 8000` and open http://localhost:8000).

No install step, build step or dependency is required.

## Deployment (GitHub Pages)
1. Create a repository and push the folder contents to the `main` branch.
2. Open **Settings → Pages**, choose **Deploy from a branch**, select `main` and `/ (root)`, then Save.
3. Your site appears at `https://<username>.github.io/<repository>/`. All paths are relative.

## Local Storage explanation
| Key | Content |
|---|---|
| `blogapp.posts` | Array of posts: id, title, description, content, category, author, cover, date, likes, featured |
| `blogapp.liked` | IDs you have liked (prevents repeat likes) |
| `blogapp.theme` | `light` or `dark` |

Invalid or corrupted data is handled safely: unreadable entries are ignored and demo posts are restored if the key is missing. Browsers allow about 5 MB per site, so uploaded covers are resized to 900px wide and compressed to JPEG (usually under 350 KB). If storage is full the app shows a clear message. Data is per browser and per device; clearing site data removes it.

## Screenshots
Add images to `screenshots/` and link them here, for example `![Home](screenshots/home.png)`.

## Future scope
User accounts and a database, Markdown editor, comments, tags, JSON import/export, RSS feed.

## Author / internship information
Name: _your name_ · Internship: SaiKet Software Development · Task 3: Professional Blog Management Application

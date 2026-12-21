// Stanley Tools Wiki settings.
// Talk pages are off until the settings for one comment service are filled in.
// See "Discussions" in CLAUDE.md for the setup steps.
window.WIKI_CONFIG = {
  discussions: {
    // "cusdis": anyone can comment with just a name (no account), and you approve
    //           each comment before it appears. Free for up to 100 approved comments a month.
    // "giscus": comments are stored in GitHub Discussions; commenters need a GitHub account.
    provider: "cusdis",

    cusdis: {
      host: "https://cusdis.com",
      appId: ""          // from your Cusdis dashboard, looks like xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
    },

    giscus: {
      repo: "",          // e.g. "stanleytoolswiki/stanleytoolswiki.github.io"
      repoId: "",        // from giscus.app, starts with "R_"
      category: "Talk",
      categoryId: ""     // from giscus.app, starts with "DIC_"
    }
  }
};

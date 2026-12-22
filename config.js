// Stanley Tools Wiki settings.
// Talk pages are off until the settings for one comment service are filled in.
// See "Discussions" in CLAUDE.md for the setup steps.
window.WIKI_CONFIG = {
  discussions: {
    // "giscus": comments are stored in this repository's GitHub Discussions;
    //           commenters need a free GitHub account. Readers without one can use the
    //           "Email a correction" link on every article.
    // "cusdis": deprecated by its maker in July 2026; don't use it for new setups.
    provider: "giscus",

    cusdis: {
      host: "https://cusdis.com",
      appId: ""          // from your Cusdis dashboard, looks like xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
    },

    giscus: {
      repo: "stanleytoolswiki/stanleytoolswiki.github.io",
      repoId: "",        // from giscus.app, starts with "R_"
      category: "Talk",
      categoryId: ""     // from giscus.app, starts with "DIC_"
    }
  }
};

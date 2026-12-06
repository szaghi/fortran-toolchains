import { withMermaid } from 'vitepress-plugin-mermaid'

const repo = 'https://github.com/szaghi/fortran-toolchains'

export default withMermaid({
  title: 'fortran-toolchains',
  description: 'Fortran toolchain images and reusable GitHub workflows: one compiler, its MPI and HDF5, in CI and locally',
  base: '/fortran-toolchains/',
  cleanUrls: true,
  lastUpdated: true,
  markdown: {
    languages: ['fortran-free-form', 'fortran-fixed-form'],
    languageAlias: {
      'fortran': 'fortran-free-form',
      'f90': 'fortran-free-form',
      'f77': 'fortran-fixed-form',
    },
  },
  themeConfig: {
    nav: [
      { text: 'Home', link: '/' },
      { text: 'Start here', link: '/guide/', activeMatch: '^/guide/' },
      { text: 'Tutorial', link: '/tutorial/', activeMatch: '^/tutorial/' },
      { text: 'Cookbook', link: '/cookbook/', activeMatch: '^/cookbook/' },
      { text: 'Reference', link: '/reference/', activeMatch: '^/reference/' },
      {
        text: 'Project',
        items: [
          { text: 'Roadmap', link: '/project/roadmap' },
        ],
      },
    ],
    sidebar: {
      '/guide/': [
        {
          text: 'Start here',
          items: [
            { text: 'What the toolchains are', link: '/guide/' },
          ],
        },
      ],
      '/tutorial/': [
        {
          text: 'Tutorial',
          items: [
            { text: 'Overview', link: '/tutorial/' },
          ],
        },
      ],
      '/cookbook/': [
        {
          text: 'Cookbook',
          items: [
            { text: 'Recipes', link: '/cookbook/' },
          ],
        },
      ],
      '/reference/': [
        {
          text: 'Reference',
          items: [
            { text: 'Overview', link: '/reference/' },
          ],
        },
      ],
      '/project/': [
        {
          text: 'Project',
          items: [
            { text: 'Roadmap', link: '/project/roadmap' },
          ],
        },
      ],
    },
    socialLinks: [{ icon: 'github', link: repo }],
    editLink: {
      pattern: `${repo}/edit/main/docs/:path`,
      text: 'Edit this page on GitHub',
    },
    search: {
      provider: 'local',
    },
  },
  mermaid: {},
  vite: {
    // an explicit modern target: Vite's default es2020 makes esbuild down-level the syntax recent mermaid releases
    // emit, which it refuses, and the build dies (PENF's site, the same fix)
    build: {
      target: 'es2022',
    },
  },
})

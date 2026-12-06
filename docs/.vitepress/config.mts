import { existsSync, readFileSync } from 'node:fs'
import { withMermaid } from 'vitepress-plugin-mermaid'

// the generated reference groups (docs/scripts/reference.mjs, run by predocs:build and predocs:dev)
const generated = new URL('../reference/_sidebar.json', import.meta.url)
const referenceGenerated = existsSync(generated) ? JSON.parse(readFileSync(generated, 'utf8')) : []

const repo = 'https://github.com/szaghi/fortran-toolchains'

export default withMermaid({
  title: 'fortran-toolchains',
  description: 'Fortran toolchain images and reusable GitHub workflows: one compiler, its MPI and HDF5, in CI and locally',
  base: '/fortran-toolchains/',
  cleanUrls: true,
  // docs/brand is the identity's generator and its notes, not a page
  srcExclude: ['brand/**'],
  lastUpdated: true,
  head: [
    ['link', { rel: 'icon', href: '/fortran-toolchains/favicon.ico', sizes: '32x32' }],
    ['link', { rel: 'icon', type: 'image/svg+xml', href: '/fortran-toolchains/favicon.svg' }],
    ['link', { rel: 'apple-touch-icon', href: '/fortran-toolchains/apple-touch-icon.png' }],
    ['meta', { name: 'theme-color', media: '(prefers-color-scheme: light)', content: '#f3ede1' }],
    ['meta', { name: 'theme-color', media: '(prefers-color-scheme: dark)', content: '#0e1116' }],
  ],
  markdown: {
    languages: ['fortran-free-form', 'fortran-fixed-form'],
    languageAlias: {
      'fortran': 'fortran-free-form',
      'f90': 'fortran-free-form',
      'f77': 'fortran-fixed-form',
    },
  },
  themeConfig: {
    logo: { light: '/mark.svg', dark: '/mark-dark.svg', alt: 'fortran-toolchains' },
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
          { text: 'Contributing', link: '/project/contributing' },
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
            { text: '1. The image is the environment', link: '/tutorial/01-image' },
            { text: '2. A FoBiS project in the image', link: '/tutorial/02-project' },
            { text: '3. Tests in CI', link: '/tutorial/03-ci-tests' },
            { text: '4. Every compiler', link: '/tutorial/04-compilers' },
            { text: '5. Docs and the coverage badge', link: '/tutorial/05-docs' },
            { text: '6. Release and install', link: '/tutorial/06-release' },
            { text: '7. When CI fails', link: '/tutorial/07-failures' },
          ],
        },
      ],
      '/cookbook/': [
        {
          text: 'Cookbook',
          items: [
            { text: 'Using the toolchains', link: '/cookbook/' },
            { text: 'Maintaining them', link: '/cookbook/maintaining' },
          ],
        },
      ],
      '/reference/': [
        {
          text: 'Reference',
          items: [
            { text: 'Overview', link: '/reference/' },
            { text: 'Images', link: '/reference/images' },
            { text: 'Toolchain ids and versioning', link: '/reference/toolchains' },
            { text: 'The environment contract', link: '/reference/contract' },
            { text: 'Setups', link: '/reference/setups' },
            { text: 'Reusable workflows', link: '/reference/workflows' },
            { text: 'Versions', link: '/reference/versions' },
            { text: 'Scripts', link: '/reference/scripts' },
          ],
        },
        ...referenceGenerated,
      ],
      '/project/': [
        {
          text: 'Project',
          items: [
            { text: 'Roadmap', link: '/project/roadmap' },
            { text: 'Contributing', link: '/project/contributing' },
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

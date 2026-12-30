<style>
/* The look of the ebook. The colours are those of templates/blood_os.toml, which the PDF uses. */
:root,[data-bs-theme="light"],[data-bs-theme="dark"]{color-scheme:dark;--ebook-accent-base:#ff4258;--ebook-accent:#ff4258;--ebook-bg:#0a0a0a;--ebook-panel:#0a0a0a;--ebook-navbar:#0a0a0a;--ebook-text:#d8d5cf;--ebook-muted:#a09d97;--ebook-border:#343230;--ebook-hover:#161618;--ebook-code-bg:#131211;--ebook-diagram-bg:#131211;--ink:#f4f2ee;--red:#dc1f3a;--hot:#ff4258;--ground:#0a0a0a;--mono:"IBM Plex Mono",ui-monospace,"SFMono-Regular",Menlo,Consolas,"DejaVu Sans Mono",monospace}
html,body{-webkit-font-smoothing:antialiased}
::selection{background:var(--hot);color:var(--ground)}
.hl{color:var(--d)!important}.hl[style*="#65737e"]{color:#a09d97!important}
#ebook-theme-toggle{display:none}
:focus-visible{outline:2px solid var(--hot);outline-offset:2px}
.ebook-navbar{border-bottom:1px solid var(--ebook-border)}
.ebook-brand{font-family:var(--mono);text-transform:uppercase;letter-spacing:.08em;font-size:.95rem;color:var(--ink)}
.ebook-brand>i{display:none}
.ebook-brand>span:first-of-type{background:var(--hot);color:var(--ground);font-weight:700;padding:.1em .5em;flex-shrink:0}
.ebook-brand .ebook-brand-sub{background:none;text-transform:none;letter-spacing:0;font-size:.8rem;color:var(--ebook-muted)}
.ebook-sidebar .ebook-nav-summary{font-family:var(--mono);font-size:.74rem;letter-spacing:.1em;color:var(--hot);border-radius:0;margin-top:.6rem}
.ebook-nav-children{margin-left:.5rem}
.ebook-nav-link{border-radius:0;font-family:var(--mono);font-size:.8rem;white-space:normal}
.ebook-nav-link.active{background:var(--hot);color:var(--ground);font-weight:700}
.toc-title{font-family:var(--mono);font-style:normal;letter-spacing:.1em}
.toc-link{font-family:var(--mono);font-size:.74rem}
.ebook-breadcrumb{font-family:var(--mono);text-transform:uppercase;letter-spacing:.08em;font-size:.72rem}
.doc-page{max-width:50rem;scroll-margin-top:130px}
.ebook-content h1,.ebook-content h2,.ebook-content h3,.ebook-content h4{font-family:var(--mono)!important;color:var(--ink)}
.ebook-content h1{font-size:clamp(1.7rem,5.2vw,2.7rem);line-height:1.12;font-weight:700;text-transform:uppercase;letter-spacing:-.02em;margin:0 0 1.6rem;padding-bottom:1.3rem;border-bottom:3px solid var(--hot);overflow-wrap:break-word}
.ebook-content h2{font-size:1.02rem;font-weight:700;text-transform:uppercase;letter-spacing:.09em;margin:3rem 0 1.1rem;padding-top:1.1rem;border-top:1px solid var(--ebook-border)}
.ebook-content h2::before{content:"";display:inline-block;width:.62em;height:.62em;background:var(--hot);margin-right:.75em}
.ebook-content h3{font-size:.95rem;font-weight:700;color:var(--hot);margin:2rem 0 .7rem}
.ebook-content p,.ebook-content li{line-height:1.72}
.ebook-content strong{color:var(--ink)}
.ebook-content h1+p>strong:first-child{background:var(--hot);color:var(--ground);padding:.12em .4em;-webkit-box-decoration-break:clone;box-decoration-break:clone;font-family:var(--mono);font-weight:700;font-size:.95em;line-height:1.9}
.ebook-content a{color:var(--hot);text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:.2em}
.ebook-content a:hover{background:var(--hot);color:var(--ground);text-decoration:none}
.ebook-content code,.ebook-content pre code{font-family:var(--mono)}
.ebook-content pre{border-radius:0;border-left:3px solid var(--red);padding:1rem 1.2rem}
.ebook-content :not(pre)>code{border-radius:0;color:var(--ink);background:#1d1c1b;border-color:#2b2a28}
.ebook-content table{font-size:.9rem}
.ebook-content th,.ebook-content td{border:0;border-bottom:1px solid var(--ebook-border);vertical-align:top;padding:.62rem .8rem .62rem 0}
.ebook-content th+th,.ebook-content td+td{padding-left:.8rem}
.ebook-content thead th{background:none;color:var(--hot);font-family:var(--mono);font-size:.74rem;text-transform:uppercase;letter-spacing:.08em;border-bottom:2px solid var(--hot)}
.ebook-content tbody tr:nth-child(even){background:none}
.ebook-content figure img,.ebook-content p>img{border:1px solid var(--ebook-border)}
.ebook-content figure figcaption{font-family:var(--mono);font-size:.75rem;text-align:left}
.ebook-content blockquote{border-left:3px solid var(--hot);color:var(--ebook-text)}
.ebook-content .ebook-intro{display:block;text-align:left;padding:1rem 0;min-height:0}
.ebook-content .ebook-intro img{border:0;width:100%;margin-bottom:1.5rem}
.ebook-content .ebook-intro h1{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);border:0;padding:0;margin:0}
.ebook-content .ebook-intro h2{border:0;padding:0;margin:0 0 1rem;color:var(--ink)}
.ebook-content .ebook-intro p{margin:0 0 1rem;max-width:44rem}
@media (max-width:600px){.ebook-content table{font-size:.86rem}.ebook-content td code{overflow-wrap:anywhere}.ebook-content th{hyphens:auto}.ebook-content h2{font-size:.95rem}}
@media (prefers-reduced-motion:reduce){.doc-page.active{animation:none}html{scroll-behavior:auto}}
</style>

![Blood System SAL](../svg/00_cover.svg)

# Blood System SAL

## The manual

Blood System SAL is the machine below a Hero as typed calls: files, processes, commands, packages, containers, git and more. It is `hero_system_sal`, written again in the language Blood. It runs beside the Rust one.

[What it is](../01_what_it_is.md) · [First start](../02_first_start.md) · [Recipes](../03_recipes.md) · [How it compares with Rust](../09_comparison.md) · [The website](https://bloodos.twin.tf/)

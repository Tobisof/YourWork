// Page texts and links. Edit here; layout and camera live in script.js.
const PROJECTS = [
  {
    title: "Blog",
    description: "DevOps write-ups on CI/CD, Docker, Kubernetes, OIDC and more, explained in plain language.",
    link: "blog/index.html",
    thumb: "assets/projects/blog.jpg",
    category: "projects",
  },
  {
    title: "Old Website",
    description: "The previous version of this portfolio - a holographic-card, dark-neon design.",
    link: "old-website/index.html",
    thumb: "assets/projects/old-website.jpg",
    category: "websites",
  },
  {
    title: "Fade Room",
    description: "Client site for a barber studio - an elegant one-page booking landing page.",
    link: "faderoom/index.html",
    thumb: "assets/projects/faderoom.jpg",
    category: "websites",
  },
  {
    title: "English Flashcards",
    description: "A bilingual EN/PL vocabulary trainer with spaced flashcards and progress tracking.",
    link: "english/index.html",
    thumb: "assets/projects/english.jpg",
    category: "experiments",
  },
  {
    title: "MineJS",
    description: "A Minecraft-style voxel survival game built from scratch in the browser with Three.js.",
    link: "minecraftai/3/index.html",
    thumb: "assets/projects/minecraftai.jpg",
    category: "experiments",
  },
  {
    title: "Christmas Card Generator",
    description: "Design and preview a personalized Christmas card with custom messages and themes.",
    link: "kartka/index.html",
    thumb: "assets/projects/kartka.jpg",
    category: "experiments",
  },
  {
    title: "PromptJutra",
    description: "An AI-powered tool that generates a full website from a text prompt.",
    link: "promptjutra/index.html",
    thumb: "assets/projects/promptjutra.jpg",
    category: "experiments",
  },
  {
    title: "Stunt Racing",
    description: "A low-poly 3D browser racing game with nitro boosts, stunts, and multiple maps.",
    link: "ai_car_game/index.html",
    thumb: "assets/projects/ai_car_game.jpg",
    category: "experiments",
  },
  {
    title: "House Projects",
    description: "Houses I model in 3D, inside and out, one page per project.",
    link: "houses/",
    thumb: "assets/projects/house-projects.svg",
    category: "projects",
  },
];

const PROJECT_CATEGORIES = [
  { key: "projects", label: "Projects" },
  { key: "websites", label: "Websites" },
  { key: "experiments", label: "Experiments" },
];

const ABOUT = {
  role: "DevOps Engineer",
  bio: "DevOps engineer with over 5 years of IT experience, understanding both business and technical needs. Experienced in cloud infrastructure, Kubernetes, and IaC (primarily Terraform). Background in AWS, Go/Python deployment, and AI automation deployment. Experienced in CCaaS, SaaS, WaaS, and DaaS.",
  stack: "Ansible · Docker · NGINX · HAProxy · Patroni · Keepalived · etcd · PostgreSQL · JasperReports (Tomcat, Jetty) · Linux · Windows Server (AD/GPO administration, FSLogix, NICE DCV) · GitLab CI/CD · Terraform (incl. Terragrunt) · AWS (EKS, EC2, S3, EFS, RDS, IAM, Secrets Manager) · ITIL 4 Foundation · Flask · ZeroTier · Kubernetes · Kubescape · JasperServer · Helm · GitOps (Argo CD / Flux) · Azure (VMs, AKS, Blob Storage, Functions) · Python · Go (learning) · Microservices Architecture · MongoDB / DocumentDB · Grafana Stack / Prometheus / Mimir / Alloy (push-based observability) · PowerShell (VM provisioning via custom_data/UserData) · AutoHotkey (AHK) / UI Automation · Claude Code (agent orchestration, custom Skill authoring) · Knowledge Graph / AI-assisted codebase analysis and automations",
  cv: "assets/Tobiasz_Lubowski_CV.pdf",
};

const TIMELINE = [
  { role: "DevOps Engineer", desc: "Automating, optimizing, and delivering value through modern cloud & CI/CD solutions - hands-on daily with Kubernetes, Terraform, Docker, and GitLab CI/CD pipelines across AWS and Azure.", current: true },
  { role: "Team Leader, KAM Department", desc: "Coordinated strategic projects and led the account team." },
  { role: "Key Account Manager", desc: "Combined presales, analytics, and customer success to grow partnerships." },
  { role: "Implementation Engineer", desc: "Deployed company platforms and prepared infrastructure for go-live." },
  { role: "2nd Line Support Engineer", desc: "Resolved complex client issues across infrastructure and applications." },
  { role: "Software Tester", desc: "Ensured quality of enterprise solutions at the start of my IT journey." },
];

const CERT_INFO = [
  { file: "cert1", title: "IBM DevOps and Software Engineering", issuer: "IBM · Coursera Professional Certificate" },
  { file: "cert2", title: "ITIL Foundation Certificate in IT Service Management", issuer: "ITIL" },
  { file: "cert3", title: "Introduction to DevOps", issuer: "IBM · Coursera" },
  { file: "cert4", title: "Introduction to Software Engineering", issuer: "IBM · Coursera" },
  { file: "cert5", title: "Introduction to Microsoft Azure Cloud Services", issuer: "Microsoft · Coursera" },
  { file: "cert6", title: "Introduction to Agile Development and Scrum", issuer: "IBM · Coursera" },
  { file: "cert7", title: "Getting Started with Git and GitHub", issuer: "IBM · Coursera" },
  { file: "cert8", title: "Deploy Containers by Using Azure Kubernetes Service", issuer: "Microsoft · Coursera" },
  { file: "cert9", title: "Continuous Delivery and Managing Builds with Azure DevOps", issuer: "Coursera Project Network" },
  { file: "cert10", title: "Azure CloudOps: Automating Infrastructure & Cost Control", issuer: "Coursera Instructor Network" },
  { file: "cert_jutra", title: "Wykorzystanie AI w Rozwoju Firmy", issuer: "Google Umiejętności Jutra AI · SGH" },
];

const QUIPS = [
  "Works on my machine 🤷",
  "It's not a bug, it's a feature.",
  "Deploying on Friday... bold move.",
  "kubectl apply -f hope.yaml",
  "99% uptime, 100% anxiety.",
  "Have you tried turning it off and on again?",
  "YAML: where indentation is love, indentation is life.",
  "There is no cloud, just someone else's computer.",
  "CI is green. I don't trust it.",
  "terraform plan... terraform pray.",
  "Merged to main. Fingers crossed.",
  "Docker fixed it. Somehow.",
  "Who set prod as the default context?!",
  "sudo make me a sandwich",
  "Rollback is my cardio.",
];

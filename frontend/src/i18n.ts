/**
 * Internacionalização das telas da Sophia (PT-BR, EN, ES).
 *
 * A chave é o texto em PT-BR usado no template; `translate` devolve a
 * tradução ou o próprio texto (fallback seguro). Sem copiar textos de
 * terceiros: todas as frases são da Sophia. Interpolação com `{nome}`.
 */

export type Locale = "pt-BR" | "en-US" | "es-ES";

export const EN: Record<string, string> = {
  "Início": "Home", "Funcionalidades": "Features", "Comandos": "Commands",
  "Planos": "Plans", "Suporte": "Support", "Idioma": "Language",
  "Alternar tema claro/escuro": "Toggle light/dark theme", "Sair": "Log out",
  "Entrar com Discord": "Login with Discord", "Convidar a Sophia": "Invite Sophia",
  "Saiba mais": "Learn more", "Painel de controle": "Control panel",
  "Menu principal": "Main menu", "Menu do painel": "Panel menu",
  "Trilha de navegação": "Breadcrumb", "Servidor": "Server",
  "Modo demonstração — dados de exemplo, sem acesso real ao Discord":
    "Demo mode — sample data, no real Discord access",
  "Bot + painel para comunidades no Discord": "Bot + panel for Discord communities",
  "Sua comunidade no Discord,": "Your Discord community,",
  "organizada com sabedoria!": "organized with wisdom!",
  "Automatize, modere e engaje sua comunidade em segundos. Painel completo, bonito e 100% personalizável para gerenciar tudo direto do navegador.":
    "Automate, moderate and engage your community in seconds. A complete, beautiful, fully customizable panel to manage everything from your browser.",
  "Servidores ativos": "Active servers", "Mensagens por mês": "Messages per month",
  "Uptime estável": "Stable uptime", "Recursos em destaque ✨": "Featured resources ✨",
  "Buscar comando… (ex.: cargo, ticket, ban)": "Search commands… (e.g. role, ticket, ban)",
  "Grátis": "Free", "Premium mensal": "Monthly Premium", "Premium anual": "Yearly Premium",
  "Para começar: boas-vindas, cargos por reação e moderação básica.":
    "To get started: welcome messages, reaction roles and basic moderation.",
  "Todos os módulos, automações, estatísticas e suporte prioritário.":
    "All modules, automations, statistics and priority support.",
  "Mesmo Premium, com desconto no plano anual.": "The same Premium, discounted on the yearly plan.",
  "Precisa de ajuda? Abra um ticket pelo painel (menu Suporte) ou fale com a equipe da MAB GEEK no servidor oficial.":
    "Need help? Open a ticket in the panel (Support menu) or talk to the MAB GEEK team on the official server.",
  "Escolha um servidor": "Choose a server", "Fechar": "Close",
  "Servidores onde você é dono, Administrador ou tem Gerenciar servidor. Entrar com Discord é só autenticação; convidar a Sophia é um fluxo separado.":
    "Servers where you are the owner, an Administrator, or have Manage Server. Login with Discord is authentication only; inviting Sophia is a separate flow.",
  "Onboarding da Casa da Sophia": "Sophia's House onboarding",
  "Pular para o conteúdo": "Skip to content",
  // Módulos e menu
  "Visão geral": "Overview", "Comunidade": "Community", "Moderação": "Moderation",
  "Segurança": "Security", "Conteúdo": "Content", "Engajamento": "Engagement",
  "Voz": "Voice", "Registros": "Logs", "Conta": "Account", "Plano": "Plan",
  "Sua conta": "Your account", "Seus servidores": "Your servers",
  "Premium pessoal": "Personal Premium", "Sophia de Bolso": "Pocket Sophia",
  "Estrelas da Sophia": "Sophia Stars", "Lojinha de Estrelas": "Stars Shop",
  "Recompensa diária": "Daily reward", "Personalização": "Personalization",
  "Notificações": "Notifications", "Layout do perfil": "Profile layout",
  "Background do perfil": "Profile background", "Insígnias": "Badges",
  "Coleções": "Collections", "Predefinições de perfil": "Profile presets",
  "Lojinha de itens": "Item shop", "Mascotes da Sophia": "Sophia mascots",
  "Par ideal": "Perfect match", "Reputações": "Reputations",
  "Chaves de API": "API keys", "Diretrizes da comunidade": "Community guidelines",
  "em breve": "coming soon", "NOVO!": "NEW!",
  // Escolha de servidores / favoritos
  "Você já está na": "You are already in", "Casa da Sophia": "Sophia's House",
  "Você ainda não está na": "You are not in yet",
  "Entre para novidades, ajuda e eventos.": "Join for news, help and events.",
  "Entrar": "Join", "Configurar": "Configure", "Dono": "Owner",
  "Administrador": "Administrator", "Sophia ativa": "Sophia is active",
  "Sophia ainda não está aqui": "Sophia is not here yet",
  "Favoritar {name}": "Favorite {name}", "Desfavoritar {name}": "Unfavorite {name}",
  "Favorito salvo no servidor ⭐": "Favorite saved on the server ⭐",
  "Favorito removido e salvo ⭐": "Favorite removed and saved ⭐",
  "Não foi possível salvar o favorito.": "Could not save the favorite.",
  "Você ainda não administra nenhum servidor. Convide a Sophia para um servidor seu para começar.":
    "You do not manage any server yet. Invite Sophia to one of your servers to get started.",
  "{configurable} servidor(es) configurável(is) de {total} no total":
    "{configurable} configurable server(s) out of {total} total",
  // Onboarding
  "Demonstração — nenhum dado real.": "Demo — no real data.",
  "Voltar": "Back", "Próximo →": "Next →", "Aceitar convite →": "Accept invite →",
  "Terminar 🎉": "Finish 🎉", "Concluir": "Done",
  "A Sophia convidou você para a comunidade oficial: novidades, ajuda, eventos e bastidores do projeto.":
    "Sophia invited you to the official community: news, help, events and behind the scenes.",
  "Os números reais da comunidade virão do back-end.":
    "The community's real numbers will come from the back end.",
  "Conecte suas contas": "Connect your accounts",
  "Opcional: vincule contas externas para cargos e avisos.":
    "Optional: link external accounts for roles and notifications.",
  "Conectado ✅": "Connected ✅", "Não conectado": "Not connected",
  "Conectar": "Connect", "Desconectar": "Disconnect",
  "Com back-end, a conexão abrirá o fluxo oficial de cada plataforma.":
    "With the back end, connecting will open each platform's official flow.",
  "Esteja por dentro ✨": "Stay in the loop ✨",
  "Escolha todas as opções que se aplicam.": "Choose all that apply.",
  "Regras da Casa 📜": "House rules 📜", "Li e concordo com as regras": "I have read and agree to the rules",
  "Respeite todas as pessoas; lembre que do outro lado há uma pessoa.":
    "Respect everyone; remember there is a person on the other side.",
  "Sem spam, flood ou divulgação sem permissão da equipe.":
    "No spam, flooding or promotion without staff permission.",
  "Sem conteúdo inadequado, ódio, assédio ou links falsos.":
    "No inappropriate content, hate, harassment or fake links.",
  "Evite CAIXA ALTA desnecessária e use os canais certos.":
    "Avoid unnecessary ALL CAPS and use the right channels.",
  "Bem-vindo(a) à Casa da Sophia! 🦉": "Welcome to Sophia's House! 🦉",
  "Que bom te ver por aqui!": "Great to see you here!",
  "Você já está na Casa da Sophia! 🏠": "You are now in Sophia's House! 🏠",
  "Novidades da Sophia": "Sophia news", "Status e manutenção": "Status and maintenance",
  "Lives da comunidade": "Community streams", "Coleções e temporadas": "Collections and seasons",
  "Sorteios": "Giveaways", "Drops rápidos": "Quick drops",
  "Bastidores e prévias": "Behind the scenes and previews",
  "Novos itens da lojinha": "New shop items",
  // Painéis da conta
  "Saldo": "Balance", "Estrelas": "Stars", "Comprar": "Buy", "Já é seu ✅": "Already yours ✅",
  "Resgatar recompensa": "Claim reward", "Resgatado hoje ✅": "Claimed today ✅",
  "Saldo atual": "Current balance", "Receber avisos": "Receive notifications",
  "Ativado": "On", "Desativado": "Off", "Escolher": "Choose", "Opção": "Option",
  "Salvar": "Save", "Prévia do perfil": "Profile preview",
  "Primeira pessoa": "First person", "Segunda pessoa": "Second person",
  "Valor personalizado (opcional, 0–100)": "Custom value (optional, 0–100)",
  "Calcular 💞": "Calculate 💞", "Membro": "Member", "Pontos": "Points",
  "Nome da chave": "Key name", "Gerar chave de demonstração": "Generate demo key",
  "Demonstração — nenhuma chave real é gerada aqui.": "Demo — no real key is generated here.",
  "Li e concordo": "I have read and agree",
  "Em breve na Sophia, com identidade própria.": "Coming soon to Sophia, with its own identity.",
  "Aguardando back-end": "Waiting for the back end", "Somente leitura": "Read only",
  "Demonstração — dados de exemplo, sem acesso real ao Discord.":
    "Demo — sample data, no real Discord access.",
  "Background Galáxia Violeta": "Violet Galaxy Background",
  "Background Biblioteca da Sophia": "Sophia's Library Background",
  "Insígnia Coruja Sábia": "Wise Owl Badge", "Insígnia Primeira Estrela": "First Star Badge",
  "Coleção Cartas da Comunidade": "Community Cards Collection",
  "Luneta de Bolso": "Pocket Telescope", "Caneca da Casa": "House Mug",
  "Mascote Corujinha": "Little Owl Mascot",
  // Módulos pendentes / genéricos
  "Escolha um servidor para continuar.": "Choose a server to continue.",
  "Carregando dados do servidor…": "Loading server data…",
  "Em breve neste servidor.": "Coming soon to this server.",
  "Módulo em construção": "Module under construction",
  "Filtros": "Filters", "Filtro antispam": "Anti-spam filter",
  "Bloquear links suspeitos": "Block suspicious links",
  "Palavras bloqueadas (uma por linha)": "Blocked words (one per line)",
  "Silêncio padrão (minutos)": "Default timeout (minutes)",
  "Salvar moderação": "Save moderation", "Ações recentes": "Recent actions",
  "Tickets": "Tickets", "Categoria": "Category", "Prioridade": "Priority",
  "Abrir ticket": "Open ticket", "Assunto": "Subject", "Detalhes": "Details",
  "Nova mensagem programada": "New scheduled message", "Título": "Title",
  "Texto": "Text", "Canal": "Channel", "Data e hora": "Date and time",
  "Programar envio": "Schedule send", "Prévia": "Preview",
  "Salas temporárias": "Temporary rooms", "Criar sala ao entrar": "Create a room on join",
  "Limite padrão de membros": "Default member limit", "Salvar voz": "Save voice settings",
  "Estatísticas de voz": "Voice statistics",
  "Nenhum comando encontrado": "No command found", "Tente outra busca.": "Try another search.",
  "demonstração": "demo", "Demonstração": "Demo",
  "Salvar alterações": "Save changes", "Mensagem de boas-vindas": "Welcome message",
  "Prévia ao vivo": "Live preview", "Quando": "When", "Quem": "Who", "Ação": "Action",
};

export const ES: Record<string, string> = {
  "Início": "Inicio", "Funcionalidades": "Funciones", "Comandos": "Comandos",
  "Planos": "Planes", "Suporte": "Soporte", "Idioma": "Idioma",
  "Alternar tema claro/escuro": "Alternar tema claro/oscuro", "Sair": "Salir",
  "Entrar com Discord": "Iniciar sesión con Discord", "Convidar a Sophia": "Invitar a Sophia",
  "Saiba mais": "Saber más", "Painel de controle": "Panel de control",
  "Menu principal": "Menú principal", "Menu do painel": "Menú del panel",
  "Trilha de navegação": "Ruta de navegación", "Servidor": "Servidor",
  "Modo demonstração — dados de exemplo, sem acesso real ao Discord":
    "Modo demostración — datos de ejemplo, sin acceso real a Discord",
  "Bot + painel para comunidades no Discord": "Bot + panel para comunidades en Discord",
  "Sua comunidade no Discord,": "Tu comunidad en Discord,",
  "organizada com sabedoria!": "¡organizada con sabiduría!",
  "Automatize, modere e engaje sua comunidade em segundos. Painel completo, bonito e 100% personalizável para gerenciar tudo direto do navegador.":
    "Automatiza, modera e involucra a tu comunidad en segundos. Un panel completo, bonito y 100% personalizable para gestionar todo desde el navegador.",
  "Servidores ativos": "Servidores activos", "Mensagens por mês": "Mensajes por mes",
  "Uptime estável": "Disponibilidad estable", "Recursos em destaque ✨": "Recursos destacados ✨",
  "Buscar comando… (ex.: cargo, ticket, ban)": "Buscar comando… (ej.: rol, ticket, ban)",
  "Grátis": "Gratis", "Premium mensal": "Premium mensual", "Premium anual": "Premium anual",
  "Para começar: boas-vindas, cargos por reação e moderação básica.":
    "Para empezar: bienvenidas, roles por reacción y moderación básica.",
  "Todos os módulos, automações, estatísticas e suporte prioritário.":
    "Todos los módulos, automatizaciones, estadísticas y soporte prioritario.",
  "Mesmo Premium, com desconto no plano anual.": "El mismo Premium, con descuento en el plan anual.",
  "Precisa de ajuda? Abra um ticket pelo painel (menu Suporte) ou fale com a equipe da MAB GEEK no servidor oficial.":
    "¿Necesitas ayuda? Abre un ticket en el panel (menú Soporte) o habla con el equipo de MAB GEEK en el servidor oficial.",
  "Escolha um servidor": "Elige un servidor", "Fechar": "Cerrar",
  "Servidores onde você é dono, Administrador ou tem Gerenciar servidor. Entrar com Discord é só autenticação; convidar a Sophia é um fluxo separado.":
    "Servidores donde eres dueño, Administrador o tienes Gestionar servidor. Iniciar sesión con Discord es solo autenticación; invitar a Sophia es un flujo separado.",
  "Onboarding da Casa da Sophia": "Bienvenida a la Casa de Sophia",
  "Pular para o conteúdo": "Saltar al contenido",
  "Visão geral": "Vista general", "Comunidade": "Comunidad", "Moderação": "Moderación",
  "Segurança": "Seguridad", "Conteúdo": "Contenido", "Engajamento": "Participación",
  "Voz": "Voz", "Registros": "Registros", "Conta": "Cuenta", "Plano": "Plan",
  "Sua conta": "Tu cuenta", "Seus servidores": "Tus servidores",
  "Premium pessoal": "Premium personal", "Sophia de Bolso": "Sophia de Bolsillo",
  "Estrelas da Sophia": "Estrellas de Sophia", "Lojinha de Estrelas": "Tiendita de Estrellas",
  "Recompensa diária": "Recompensa diaria", "Personalização": "Personalización",
  "Notificações": "Notificaciones", "Layout do perfil": "Diseño del perfil",
  "Background do perfil": "Fondo del perfil", "Insígnias": "Insignias",
  "Coleções": "Colecciones", "Predefinições de perfil": "Preajustes de perfil",
  "Lojinha de itens": "Tiendita de objetos", "Mascotes da Sophia": "Mascotas de Sophia",
  "Par ideal": "Pareja ideal", "Reputações": "Reputaciones",
  "Chaves de API": "Claves de API", "Diretrizes da comunidade": "Directrices de la comunidad",
  "em breve": "pronto", "NOVO!": "¡NUEVO!",
  "Você já está na": "Ya estás en", "Casa da Sophia": "Casa de Sophia",
  "Você ainda não está na": "Todavía no estás en",
  "Entre para novidades, ajuda e eventos.": "Entra para novedades, ayuda y eventos.",
  "Entrar": "Entrar", "Configurar": "Configurar", "Dono": "Dueño",
  "Administrador": "Administrador", "Sophia ativa": "Sophia activa",
  "Sophia ainda não está aqui": "Sophia aún no está aquí",
  "Favoritar {name}": "Marcar {name} como favorito",
  "Desfavoritar {name}": "Quitar {name} de favoritos",
  "Favorito salvo no servidor ⭐": "Favorito guardado en el servidor ⭐",
  "Favorito removido e salvo ⭐": "Favorito eliminado y guardado ⭐",
  "Não foi possível salvar o favorito.": "No se pudo guardar el favorito.",
  "Você ainda não administra nenhum servidor. Convide a Sophia para um servidor seu para começar.":
    "Todavía no administras ningún servidor. Invita a Sophia a uno de tus servidores para empezar.",
  "{configurable} servidor(es) configurável(is) de {total} no total":
    "{configurable} servidor(es) configurable(s) de {total} en total",
  "Demonstração — nenhum dado real.": "Demostración — ningún dato real.",
  "Voltar": "Volver", "Próximo →": "Siguiente →", "Aceitar convite →": "Aceptar invitación →",
  "Terminar 🎉": "Terminar 🎉", "Concluir": "Concluir",
  "A Sophia convidou você para a comunidade oficial: novidades, ajuda, eventos e bastidores do projeto.":
    "Sophia te invitó a la comunidad oficial: novedades, ayuda, eventos y bastidores del proyecto.",
  "Os números reais da comunidade virão do back-end.":
    "Los números reales de la comunidad vendrán del back end.",
  "Conecte suas contas": "Conecta tus cuentas",
  "Opcional: vincule contas externas para cargos e avisos.":
    "Opcional: vincula cuentas externas para roles y avisos.",
  "Conectado ✅": "Conectado ✅", "Não conectado": "No conectado",
  "Conectar": "Conectar", "Desconectar": "Desconectar",
  "Com back-end, a conexão abrirá o fluxo oficial de cada plataforma.":
    "Con el back end, la conexión abrirá el flujo oficial de cada plataforma.",
  "Esteja por dentro ✨": "Mantente al tanto ✨",
  "Escolha todas as opções que se aplicam.": "Elige todas las opciones que apliquen.",
  "Regras da Casa 📜": "Reglas de la Casa 📜",
  "Li e concordo com as regras": "Leí y acepto las reglas",
  "Respeite todas as pessoas; lembre que do outro lado há uma pessoa.":
    "Respeta a todas las personas; recuerda que del otro lado hay una persona.",
  "Sem spam, flood ou divulgação sem permissão da equipe.":
    "Sin spam, flood ni promoción sin permiso del equipo.",
  "Sem conteúdo inadequado, ódio, assédio ou links falsos.":
    "Sin contenido inadecuado, odio, acoso ni enlaces falsos.",
  "Evite CAIXA ALTA desnecessária e use os canais certos.":
    "Evita MAYÚSCULAS innecesarias y usa los canales correctos.",
  "Bem-vindo(a) à Casa da Sophia! 🦉": "¡Bienvenido(a) a la Casa de Sophia! 🦉",
  "Que bom te ver por aqui!": "¡Qué bueno verte por aquí!",
  "Você já está na Casa da Sophia! 🏠": "¡Ya estás en la Casa de Sophia! 🏠",
  "Novidades da Sophia": "Novedades de Sophia", "Status e manutenção": "Estado y mantenimiento",
  "Lives da comunidade": "Directos de la comunidad",
  "Coleções e temporadas": "Colecciones y temporadas",
  "Sorteios": "Sorteos", "Drops rápidos": "Drops rápidos",
  "Bastidores e prévias": "Bastidores y avances",
  "Novos itens da lojinha": "Nuevos objetos de la tiendita",
  "Saldo": "Saldo", "Estrelas": "Estrellas", "Comprar": "Comprar",
  "Já é seu ✅": "Ya es tuyo ✅",
  "Resgatar recompensa": "Reclamar recompensa", "Resgatado hoje ✅": "Reclamado hoy ✅",
  "Saldo atual": "Saldo actual", "Receber avisos": "Recibir avisos",
  "Ativado": "Activado", "Desativado": "Desactivado", "Escolher": "Elegir",
  "Opção": "Opción", "Salvar": "Guardar", "Prévia do perfil": "Vista previa del perfil",
  "Primeira pessoa": "Primera persona", "Segunda pessoa": "Segunda persona",
  "Valor personalizado (opcional, 0–100)": "Valor personalizado (opcional, 0–100)",
  "Calcular 💞": "Calcular 💞", "Membro": "Miembro", "Pontos": "Puntos",
  "Nome da chave": "Nombre de la clave",
  "Gerar chave de demonstração": "Generar clave de demostración",
  "Demonstração — nenhuma chave real é gerada aqui.":
    "Demostración — aquí no se genera ninguna clave real.",
  "Li e concordo": "Leí y acepto",
  "Em breve na Sophia, com identidade própria.": "Pronto en Sophia, con identidad propia.",
  "Aguardando back-end": "Esperando el back end", "Somente leitura": "Solo lectura",
  "Demonstração — dados de exemplo, sem acesso real ao Discord.":
    "Demostración — datos de ejemplo, sin acceso real a Discord.",
  "Background Galáxia Violeta": "Fondo Galaxia Violeta",
  "Background Biblioteca da Sophia": "Fondo Biblioteca de Sophia",
  "Insígnia Coruja Sábia": "Insignia Búho Sabio",
  "Insígnia Primeira Estrela": "Insignia Primera Estrella",
  "Coleção Cartas da Comunidade": "Colección Cartas de la Comunidad",
  "Luneta de Bolso": "Telescopio de Bolsillo", "Caneca da Casa": "Taza de la Casa",
  "Mascote Corujinha": "Mascota Lechucita",
  "Escolha um servidor para continuar.": "Elige un servidor para continuar.",
  "Carregando dados do servidor…": "Cargando datos del servidor…",
  "Em breve neste servidor.": "Pronto en este servidor.",
  "Módulo em construção": "Módulo en construcción",
  "Filtros": "Filtros", "Filtro antispam": "Filtro antispam",
  "Bloquear links suspeitos": "Bloquear enlaces sospechosos",
  "Palavras bloqueadas (uma por linha)": "Palabras bloqueadas (una por línea)",
  "Silêncio padrão (minutos)": "Silencio predeterminado (minutos)",
  "Salvar moderação": "Guardar moderación", "Ações recentes": "Acciones recientes",
  "Tickets": "Tickets", "Categoria": "Categoría", "Prioridade": "Prioridad",
  "Abrir ticket": "Abrir ticket", "Assunto": "Asunto", "Detalhes": "Detalles",
  "Nova mensagem programada": "Nuevo mensaje programado", "Título": "Título",
  "Texto": "Texto", "Canal": "Canal", "Data e hora": "Fecha y hora",
  "Programar envio": "Programar envío", "Prévia": "Vista previa",
  "Salas temporárias": "Salas temporales", "Criar sala ao entrar": "Crear sala al entrar",
  "Limite padrão de membros": "Límite predeterminado de miembros",
  "Salvar voz": "Guardar voz", "Estatísticas de voz": "Estadísticas de voz",
  "Salvar alterações": "Guardar cambios", "Mensagem de boas-vindas": "Mensaje de bienvenida",
  "Prévia ao vivo": "Vista previa en vivo", "Quando": "Cuándo",
  "Quem": "Quién", "Ação": "Acción",
  "Nenhum comando encontrado": "Ningún comando encontrado", "Tente outra busca.": "Prueba otra búsqueda.",
  "demonstração": "demostración", "Demonstração": "Demostración",
};

const DICTS: Record<Locale, Record<string, string>> = {
  "pt-BR": {},
  "en-US": EN,
  "es-ES": ES,
};

export function translate(
  locale: Locale,
  text: string,
  vars: Record<string, string | number> = {},
): string {
  const template = DICTS[locale][text] ?? text;
  return template.replace(/\{(\w+)\}/g, (match, key: string) =>
    key in vars ? String(vars[key]) : match,
  );
}

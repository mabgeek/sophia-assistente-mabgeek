// Configuração pública do front-end da Sophia.
// Para ativar o login real via SSO do Discord, preencha clientId com o
// Client ID da aplicação no Discord Developer Portal e cadastre a mesma
// redirectUri nas configurações OAuth2 da aplicação.
// Sem clientId, o botão "Entrar com Discord" abre o painel em modo demonstração.
window.SOPHIA_CONFIG = {
  discordClientId: "",
  discordRedirectUri: window.location.origin + window.location.pathname,
  discordScopes: "identify guilds",
  apiBaseUrl: ""
};

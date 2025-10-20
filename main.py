import discord   
""" BIBLIOTECA PARA CRIAR O BOT E FAZER ELE INTERAGIR COM O DISCORD """

import asyncio 
""" UMA FUNÇÃO ASSÍNCRONA É UMA FUNÇÃO QUE NÃO TRAVA 
O RESTO DO PROGRAMA ENQUANTO ELA ESPERA ALGO ACONTECER. """

import yt_dlp 
""" FERRAMENTA PARA EXTRAIR ÁUDIO DOS 
VÍDEOS DO YOUTUBE """

# Função principal que inicia o bot
def bot_start():

    TOKEN = ""  # Token do seu bot do Discord

    # Define as permissões básicas que o bot vai ter
    intents = discord.Intents.default()
    intents.message_content = True  # Permite que o bot leia o conteúdo das mensagens

    # Cria a instância principal do bot com as permissões configuradas
    bot = discord.Client(intents=intents)
    """ é o que representa o bot no Discord """

    voz_clients = {}
    """ DICIONÁRIO QUE GUARDA AS CONEXÕES DO BOT NOS SERVIDORES 
    CASO ELE ESTEJA EM 2 SERVIDORES ELE IRAR SALVAR A CONEXÃO NOS 2 """

    # Configurações do yt_dlp, que é usado para pegar o áudio do YouTube
    yt_dl_options = {
        "format": "bestaudio/best",  # Pega o melhor formato de áudio disponível
        "noplaylist": True,          # Impede tocar playlists inteiras, só uma música por vez
        "nocheckcertificate": True,  # Ignora erros de certificado SSL (conexão insegura)
        "ignoreerrors": False, #off  # Interrompe se ocorrer erro ao baixar informações
        "logtostderr": False, #off   # Não mostra logs no terminal
        "quiet": True,               # Modo silencioso (sem mostrar mensagens no terminal enquanto busca o áudio)
        "no_warnings": True,         # Oculta avisos do yt_dlp
        "default_search": "auto",    # Se o usuário não mandar link, o yt_dlp pesquisa no YouTube
        "extractor_args": {"youtube": {"player_client": "web"}}  # Define o tipo de cliente usado pra extrair o áudio
        #""" ISSO FAZ COM QUE O YT_DLP AJA COMO UM PLAYER DE MUSICA """
    }

    # Cria o objeto responsável por lidar com downloads e extrações do YouTube
    ytdl = yt_dlp.YoutubeDL(yt_dl_options)

    # Configurações do FFmpeg, que processa o áudio
    ffmpeg_options = {
        # Antes de tocar, tenta reconectar automaticamente se o stream cair
        'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
        # Remove o vídeo (-vn) e deixa o volume em 25% do original
        'options': '-vn -filter:a "volume=0.25"'
    }

    # Evento chamado quando o bot estiver pronto e conectado
    @bot.event
    async def on_ready():
        print(f"{bot.user} está pronto para tocar!")

    # Evento chamado quando o bot recebe uma mensagem
    @bot.event
    async def on_message(message):

        # Ignora mensagens enviadas por outros bots (incluindo ele mesmo)
        if message.author.bot:
            return
        
        # --- Comando !play ---
        if message.content.startswith("!play"):
            # Verifica se o bot já está conectado em um canal de voz neste servidor
            """ Verifica se o servidor já está na lista e se o bot ainda está conectado nela. """
            if message.guild.id in voz_clients and voz_clients[message.guild.id].is_connected():
                
                # Se já estiver conectado, ela vai reaproveitar essa conexão
                voice_client = voz_clients[message.guild.id]
            else:
                # Se o autor da mensagem não for bot e estiver em um canal de voz
                """ Se o autor não for um bot, estiver em um canal de voz e o canal 
                existir. """
                if not message.author.bot and message.author.voice and message.author.voice.channel:
                    
                    # Conecta o bot ao canal de voz do autor
                    voice_client = await message.author.voice.channel.connect()
                    """ O AWAIT SERVE PRA ELE ESPERAR ESSA PARTE TERMINAR ANTES DE CONTINUAR, 
                    MAS SEM TRAVAR O BOT."""

                    # Guarda a conexão de voz desse servidor no dicionário
                    voz_clients[message.guild.id] = voice_client
                else:
                    # Se o usuário não estiver em um canal de voz, avisa e para a execução
                    await message.channel.send("Você precisa estar em um canal de voz!")
                    return

            # Pega o link da música (o segundo elemento depois do "!play")
            url = message.content.split()[1] 
            print(f"URL: {url}")   

            # Cria um loop assíncrono para rodar o yt_dlp sem travar o bot
            loop = asyncio.get_event_loop()
            """ PEGO O LOOP QUE CONTROLA AS FUNÇÕES ASSÍNCRONAS, PARA RODAR TAREDAS EM SEGUNDO PLANO
            SEM TRAVAR """

            # Extrai informações do vídeo (como título e URL do áudio)
            data = await loop.run_in_executor(None, lambda: ytdl.extract_info(url, download=False))
            """ RUN_IN_EXECUTOR FAZ RODAR EM SEGUNDO PLANO """
            """ LAMBDA É UMA FUNÇÃO ANÔNIMA SERVE PARA COLOCAR UMA FUNÇÃO SEM NOME QUE RODA 
            EM UMA UNICA LINHA """

            # Se não conseguir obter informações, avisa o usuário
            """ Se não tiver data ou url não estiver em data """
            if not data or "url" not in data:
                await message.channel.send("Erro ao obter as informações da música.")
                return
            
            # Pega a URL direta do áudio para o FFmpeg reproduzir
            song = data['url'] 

            # Cria o player de áudio com as opções definidas
            player = discord.FFmpegOpusAudio(song, **ffmpeg_options)

            # Se já estiver tocando algo, para antes de iniciar a nova música
            if voice_client.is_playing():
                voice_client.stop()

            # Começa a tocar o áudio
            voice_client.play(player)

            # Envia no chat o nome da música que está tocando
            await message.channel.send(f"Tocando agora: {data.get('title', 'Música desconhecida')}")

        # --- Comando !stop ---
        if message.content.startswith("!stop"):
            
            # Verifica se o bot está conectado neste servidor
            """ Se o ID do servidor estiver em voz_clients,
            no caso conectado ao servidor """
            if message.guild.id in voz_clients:
                # Para a música
                voz_clients[message.guild.id].stop()
                # Desconecta o bot do canal de voz
                await voz_clients[message.guild.id].disconnect()

                # Remove a conexão da lista de conexões
                del voz_clients[message.guild.id]
                """ SERVE PARA NÃO FICA QUARDANDO CONEXÕES ANTIGAS E ENCHER A LISTA """
                
                await message.channel.send("Bot desconectado do canal de voz.")

            
    # Inicia o bot com o token
    bot.run(TOKEN)

bot_start()

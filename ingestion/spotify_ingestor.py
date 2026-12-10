# ingestion/spotify_ingestor.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import spotipy
from spotipy.oauth2 import SpotifyOAuth
from memory.retriever import Retriever
import config

class SpotifyIngestor:
    def __init__(self):
        self.retriever = Retriever()
        self.sp = spotipy.Spotify(auth_manager=SpotifyOAuth(
            client_id     = config.SPOTIFY_CLIENT_ID,
            client_secret = config.SPOTIFY_CLIENT_SECRET,
            redirect_uri  = config.SPOTIFY_REDIRECT_URI,
            scope         = "user-library-read playlist-read-private user-top-read"
        ))

    def ingest_playlists(self):
        playlists = self.sp.current_user_playlists()
        for playlist in playlists['items']:
            name   = playlist['name']
            pid    = playlist['id']
            tracks = self.sp.playlist_tracks(pid)
            songs  = []
            for item in tracks['items']:
                track = item.get('track')
                if track:
                    songs.append(f"{track['name']} by {', '.join([a['name'] for a in track['artists']])}")

            text = f"Playlist: {name}\nSongs:\n" + "\n".join(songs)
            meta = {
                "source"  : "spotify",
                "type"    : "playlist",
                "name"    : name,
                "user_id" : "rahul"
            }
            self.retriever.add_to_memory(
                chunks   =[text],
                metadatas=[meta],
                ids      =[f"spotify_playlist_{pid}"]
            )
            print(f"✅ Ingested playlist: {name} ({len(songs)} songs)")

    def ingest_top_tracks(self):
        results = self.sp.current_user_top_tracks(limit=50)
        songs   = []
        for track in results['items']:
            songs.append(f"{track['name']} by {', '.join([a['name'] for a in track['artists']])}")

        text = "Rahul's top 50 most played songs:\n" + "\n".join(songs)
        meta = {
            "source"  : "spotify",
            "type"    : "top_tracks",
            "user_id" : "rahul"
        }
        self.retriever.add_to_memory(
            chunks   =[text],
            metadatas=[meta],
            ids      =["spotify_top_tracks"]
        )
        print(f" Ingested top {len(songs)} tracks")

    def ingest(self):
        self.ingest_playlists()
        self.ingest_top_tracks()

if __name__ == "__main__":
    s = SpotifyIngestor()
    s.ingest()
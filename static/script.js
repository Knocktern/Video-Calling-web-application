// WebRTC Video Calling Script
class VideoCall {
    constructor(roomId) {
        this.roomId = roomId;
        this.localStream = null;
        this.screenStream = null;
        this.peers = {}; // sid -> RTCPeerConnection
        this.sidToUsername = {}; // sid -> username for UI
        this.socket = io();
        this.isMuted = false;
        this.isScreenSharing = false;
        
        this.initializeSocket();
        this.initializeUI();
    }
    
    initializeSocket() {
        // Join the room
        this.socket.emit('join', { room: this.roomId });
        
        // Initial participant list (others already in the room)
        this.socket.on('participants', (data) => {
            const list = Array.isArray(data.participants) ? data.participants : [];
            list.forEach(p => {
                this.sidToUsername[p.sid] = p.username;
                this.addUserToList(p.sid, p.username);
                // Create offer for existing peer
                setTimeout(() => this.createOffer(p.sid), 300);
            });
        });
        
        // Handle user joined
        this.socket.on('user_joined', (data) => {
            if (!data || !data.sid) return;
            if (data.sid === this.socket.id) return; // ignore self
            console.log('User joined:', data.username, data.sid);
            this.sidToUsername[data.sid] = data.username;
            this.addUserToList(data.sid, data.username);
            
            // Create offer for new peer
            setTimeout(() => this.createOffer(data.sid), 500);
        });
        
        // Handle user left
        this.socket.on('user_left', (data) => {
            if (!data || !data.sid) return;
            console.log('User left:', data.username, data.sid);
            this.removeUserFromList(data.sid);
            this.removePeer(data.sid);
            delete this.sidToUsername[data.sid];
        });
        
        // Handle WebRTC offer
        this.socket.on('offer', (data) => {
            if (!data || !data.from) return;
            console.log('Received offer from:', data.from);
            this.handleOffer(data.offer, data.from);
        });
        
        // Handle WebRTC answer
        this.socket.on('answer', (data) => {
            if (!data || !data.from) return;
            console.log('Received answer from:', data.from);
            this.handleAnswer(data.answer, data.from);
        });
        
        // Handle ICE candidates
        this.socket.on('ice_candidate', (data) => {
            if (!data || !data.from) return;
            console.log('Received ICE candidate from:', data.from);
            this.handleIceCandidate(data.candidate, data.from);
        });
    }
    
    initializeUI() {
        // Get DOM elements
        this.localVideo = document.getElementById('localVideo');
        this.remoteVideo = document.getElementById('remoteVideo');
        this.muteBtn = document.getElementById('muteBtn');
        this.screenShareBtn = document.getElementById('screenShareBtn');
        this.endCallBtn = document.getElementById('endCallBtn');
        this.membersList = document.getElementById('membersList');
        
        // Add event listeners
        this.muteBtn.addEventListener('click', () => this.toggleMute());
        this.screenShareBtn.addEventListener('click', () => this.toggleScreenShare());
        this.endCallBtn.addEventListener('click', () => this.endCall());
        
        // Initialize local video
        this.startLocalVideo();
    }
    
    async startLocalVideo() {
        try {
            this.localStream = await navigator.mediaDevices.getUserMedia({
                video: true,
                audio: true
            });
            
            this.localVideo.srcObject = this.localStream;
            console.log('Local video started');
        } catch (error) {
            console.error('Error accessing media devices:', error);
            alert('Error accessing camera/microphone. Please check permissions.');
        }
    }
    
    addUserToList(sid, username) {
        if (!sid) return;
        const memberId = `member-${sid}`;
        if (document.getElementById(memberId)) return;
        
        const memberItem = document.createElement('div');
        memberItem.className = 'member-item';
        memberItem.id = memberId;
        memberItem.innerHTML = `
            <span class="member-name">${username || sid}</span>
            <span class="member-status online">●</span>
        `;
        this.membersList.appendChild(memberItem);
    }
    
    removeUserFromList(sid) {
        const memberItem = document.getElementById(`member-${sid}`);
        if (memberItem) {
            memberItem.remove();
        }
    }
    
    async createPeerConnection(sid) {
        const peerConnection = new RTCPeerConnection({
            iceServers: [
                { urls: 'stun:stun.l.google.com:19302' }
            ]
        });
        
        // Add local stream tracks to peer connection
        if (this.localStream) {
            this.localStream.getTracks().forEach(track => {
                peerConnection.addTrack(track, this.localStream);
            });
        }
        
        // Handle ICE candidates
        peerConnection.onicecandidate = (event) => {
            if (event.candidate) {
                this.socket.emit('ice_candidate', {
                    to: sid,
                    candidate: event.candidate
                });
            }
        };
        
        // Handle remote stream
        peerConnection.ontrack = (event) => {
            console.log('Received remote stream from:', sid);
            this.addRemoteVideo(sid, event.streams[0]);
            if (this.remoteVideo && !this.remoteVideo.srcObject) {
                try { this.remoteVideo.play(); } catch (e) { /* ignore */ }
            }
        };

        // Auto-renegotiate when needed (e.g., after replaceTrack)
        peerConnection.onnegotiationneeded = async () => {
            try {
                await this.renegotiatePeer(sid);
            } catch (err) {
                console.error('Negotiation error with', sid, err);
            }
        };
        
        return peerConnection;
    }
    
    async handleOffer(offer, fromSid) {
        let peerConnection = this.peers[fromSid];
        if (!peerConnection) {
            peerConnection = await this.createPeerConnection(fromSid);
            this.peers[fromSid] = peerConnection;
        }
        const remoteDesc = new RTCSessionDescription(offer);
        if (peerConnection.signalingState === 'have-local-offer') {
            // Rollback local offer to accept remote offer (glare handling)
            await peerConnection.setLocalDescription({ type: 'rollback' });
        }
        await peerConnection.setRemoteDescription(remoteDesc);
        const answer = await peerConnection.createAnswer();
        await peerConnection.setLocalDescription(answer);
        
        this.socket.emit('answer', {
            to: fromSid,
            answer: answer
        });
    }
    
    // Create and send offer to a peer
    async createOffer(sid) {
        let peerConnection = this.peers[sid];
        if (!peerConnection) {
            peerConnection = await this.createPeerConnection(sid);
            this.peers[sid] = peerConnection;
        }
        
        const offer = await peerConnection.createOffer();
        await peerConnection.setLocalDescription(offer);
        
        this.socket.emit('offer', {
            to: sid,
            offer: offer
        });
    }

    // Renegotiate with an existing peer (e.g., after screen share starts/stops)
    async renegotiatePeer(sid) {
        const peerConnection = this.peers[sid];
        if (!peerConnection) return;
        const offer = await peerConnection.createOffer();
        await peerConnection.setLocalDescription(offer);
        this.socket.emit('offer', {
            to: sid,
            offer: offer
        });
    }
    
    async handleAnswer(answer, fromSid) {
        const peerConnection = this.peers[fromSid];
        if (peerConnection) {
            await peerConnection.setRemoteDescription(new RTCSessionDescription(answer));
        }
    }
    
    async handleIceCandidate(candidate, fromSid) {
        const peerConnection = this.peers[fromSid];
        if (peerConnection) {
            await peerConnection.addIceCandidate(new RTCIceCandidate(candidate));
        }
    }
    
    removePeer(sid) {
        const peerConnection = this.peers[sid];
        if (peerConnection) {
            peerConnection.close();
            delete this.peers[sid];
        }
        
        // If no peers remain, clear remote stage
        if (Object.keys(this.peers).length === 0 && this.remoteVideo) {
            this.remoteVideo.srcObject = null;
        }
    }
    
    addRemoteVideo(sid, stream) {
        // Attach the incoming stream to the main remote video element
        if (this.remoteVideo) {
            this.remoteVideo.srcObject = stream;
        }
    }
    
    async toggleMute() {
        if (this.localStream) {
            const audioTrack = this.localStream.getAudioTracks()[0];
            if (audioTrack) {
                audioTrack.enabled = !audioTrack.enabled;
                this.isMuted = !audioTrack.enabled;
                
                this.muteBtn.textContent = this.isMuted ? 'Unmute' : 'Mute';
                this.muteBtn.className = this.isMuted ? 'btn btn-danger' : 'btn btn-primary';
            }
        }
    }
    
    async toggleScreenShare() {
        if (this.isScreenSharing) {
            await this.stopScreenShare();
        } else {
            await this.startScreenShare();
        }
    }
    
    async startScreenShare() {
        try {
            this.screenStream = await navigator.mediaDevices.getDisplayMedia({
                video: true,
                audio: false
            });
            
            // Replace video track in local stream
            const videoTrack = this.screenStream.getVideoTracks()[0];
            const senders = this.getAllVideoSenders();
            await Promise.all(senders.map(s => s.replaceTrack(videoTrack)));

            // Update local preview to screen stream
            if (this.localVideo) {
                const preview = new MediaStream([videoTrack]);
                this.localVideo.srcObject = preview;
            }
            
            this.isScreenSharing = true;
            this.screenShareBtn.textContent = 'Stop Sharing';
            this.screenShareBtn.className = 'btn btn-danger';
            
            // Handle screen share stop
            videoTrack.onended = () => {
                this.stopScreenShare();
            };

            // Renegotiate with all peers so they receive the new track
            await Promise.all(Object.keys(this.peers).map(sid => this.renegotiatePeer(sid)));
            
        } catch (error) {
            console.error('Error starting screen share:', error);
            alert('Error starting screen share. Please try again.');
        }
    }
    
    async stopScreenShare() {
        if (this.screenStream) {
            this.screenStream.getTracks().forEach(track => track.stop());
            this.screenStream = null;
        }
        
        // Restore camera video
        const videoTrack = this.localStream ? this.localStream.getVideoTracks()[0] : null;
        if (videoTrack) {
            const senders = this.getAllVideoSenders();
            await Promise.all(senders.map(s => s.replaceTrack(videoTrack)));
            // Restore local preview
            if (this.localVideo) {
                this.localVideo.srcObject = this.localStream;
            }
        }
        
        this.isScreenSharing = false;
        this.screenShareBtn.textContent = 'Share Screen';
        this.screenShareBtn.className = 'btn btn-secondary';

        // Renegotiate back to camera with all peers
        await Promise.all(Object.keys(this.peers).map(sid => this.renegotiatePeer(sid)));
    }
    
    getVideoSender() {
        // Get video sender from any peer connection
        for (const peerConnection of Object.values(this.peers)) {
            const sender = peerConnection.getSenders().find(s => 
                s.track && s.track.kind === 'video'
            );
            if (sender) return sender;
        }
        return null;
    }
    
    getAllVideoSenders() {
        const senders = [];
        for (const peerConnection of Object.values(this.peers)) {
            peerConnection.getSenders().forEach(s => {
                if (s.track && s.track.kind === 'video') {
                    senders.push(s);
                }
            });
        }
        return senders;
    }
    
    endCall() {
        // Stop all streams
        if (this.localStream) {
            this.localStream.getTracks().forEach(track => track.stop());
        }
        
        if (this.screenStream) {
            this.screenStream.getTracks().forEach(track => track.stop());
        }
        
        // Close all peer connections
        Object.values(this.peers).forEach(peerConnection => {
            peerConnection.close();
        });
        
        // Leave the room
        this.socket.emit('leave', { room: this.roomId });
        
        // Redirect to rooms page
        window.location.href = '/rooms';
    }
}

// Initialize video call when page loads
document.addEventListener('DOMContentLoaded', function() {
    const roomId = window.location.pathname.split('/').pop();
    if (roomId && !isNaN(roomId)) {
        window.videoCall = new VideoCall(roomId);
    }
});

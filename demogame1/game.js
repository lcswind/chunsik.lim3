// 게임 설정
const canvas = document.getElementById('gameCanvas');
const ctx = canvas.getContext('2d');

const gameWidth = canvas.width;
const gameHeight = canvas.height;

// Web Audio API 초기화
let audioContext;
function initAudio() {
    if (!audioContext) {
        audioContext = new (window.AudioContext || window.webkitAudioContext)();
    }
}

// 사운드 이펙트 함수들
function playSound(frequency, duration, type = 'sine') {
    initAudio();
    const oscillator = audioContext.createOscillator();
    const gainNode = audioContext.createGain();
    
    oscillator.connect(gainNode);
    gainNode.connect(audioContext.destination);
    
    oscillator.frequency.value = frequency;
    oscillator.type = type;
    
    gainNode.gain.setValueAtTime(0.3, audioContext.currentTime);
    gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + duration);
    
    oscillator.start(audioContext.currentTime);
    oscillator.stop(audioContext.currentTime + duration);
}

function playShootSound() {
    playSound(800, 0.1, 'square');
}

function playExplosionSound() {
    playSound(400, 0.2, 'triangle');
}

function playItemPickupSound() {
    playSound(1200, 0.15, 'sine');
}

function playDamageSound() {
    playSound(200, 0.2, 'square');
}

// 게임 상태
let gameRunning = false;
let gameSpeed = 2;
let score = 0;
let lives = 3;
let level = 1;
let enemySpawnRate = 100;

// 플레이어 객체
const player = {
    x: gameWidth / 2 - 20,
    y: gameHeight - 50,
    width: 40,
    height: 30,
    speed: 5,
    dx: 0,
    bulletLevel: 1  // 1: 1발, 2: 2발, 3: 4발
};

// 배열
let bullets = [];
let enemies = [];
let enemyBullets = [];
let particles = [];
let items = [];

// 키 입력 상태
const keys = {};

// 이벤트 리스너
document.addEventListener('keydown', (e) => {
    keys[e.key] = true;

    // 스페이스바로 발사
    if (e.key === ' ') {
        e.preventDefault();
        shoot();
    }
});

document.addEventListener('keyup', (e) => {
    keys[e.key] = false;
});

// 게임 시작 함수
function startGame() {
    document.getElementById('gameStart').style.display = 'none';
    document.getElementById('gameOver').style.display = 'none';
    gameRunning = true;
    score = 0;
    lives = 3;
    level = 1;
    gameSpeed = 2;
    enemySpawnRate = 100;
    bullets = [];
    enemies = [];
    enemyBullets = [];
    particles = [];
    items = [];
    player.x = gameWidth / 2 - 20;
    player.y = gameHeight - 50;
    player.bulletLevel = 1;
    gameLoop();
}

// 게임 루프
function gameLoop() {
    update();
    draw();

    if (gameRunning) {
        requestAnimationFrame(gameLoop);
    }
}

// 업데이트 함수
function update() {
    // 플레이어 이동
    if (keys['ArrowLeft'] && player.x > 0) {
        player.x -= player.speed;
    }
    if (keys['ArrowRight'] && player.x < gameWidth - player.width) {
        player.x += player.speed;
    }

    // 총알 업데이트
    for (let i = bullets.length - 1; i >= 0; i--) {
        bullets[i].y -= 7;

        // 화면 밖인 총알 제거
        if (bullets[i].y < 0) {
            bullets.splice(i, 1);
            continue;
        }

        // 적과의 충돌 감지
        for (let j = enemies.length - 1; j >= 0; j--) {
            if (isColliding(bullets[i], enemies[j])) {
                score += 10 * level;
                playShootSound();
                createExplosion(enemies[j].x + enemies[j].width / 2, enemies[j].y + enemies[j].height / 2);
                playExplosionSound();
                
                // 랜덤하게 아이템 드롭
                if (Math.random() < 0.3) {
                    const itemType = Math.random() < 0.5 ? 'bullet2' : 'bullet4';
                    items.push({
                        x: enemies[j].x + enemies[j].width / 2 - 10,
                        y: enemies[j].y,
                        width: 20,
                        height: 20,
                        type: itemType,
                        speed: gameSpeed
                    });
                }
                
                enemies.splice(j, 1);
                bullets.splice(i, 1);
                break;
            }
        }
    }

    // 적 생성
    if (Math.random() < enemySpawnRate / 1000) {
        createEnemy();
    }

    // 적 업데이트
    for (let i = enemies.length - 1; i >= 0; i--) {
        enemies[i].y += gameSpeed;
        enemies[i].x += enemies[i].vx;

        // 좌우 경계에서 반사
        if (enemies[i].x < 0 || enemies[i].x + enemies[i].width > gameWidth) {
            enemies[i].vx *= -1;
        }

        // 플레이어와의 충돌
        if (isColliding(player, enemies[i])) {
            lives--;
            playDamageSound();
            createExplosion(player.x + player.width / 2, player.y + player.height / 2);
            enemies.splice(i, 1);
            if (lives <= 0) {
                endGame();
            }
            continue;
        }

        // 화면 밖인 적 제거
        if (enemies[i].y > gameHeight) {
            enemies.splice(i, 1);
        }

        // 랜덤하게 적이 총알 발사
        if (Math.random() < 0.01) {
            enemyBullets.push({
                x: enemies[i].x + enemies[i].width / 2,
                y: enemies[i].y + enemies[i].height,
                width: 4,
                height: 10,
                speed: 3
            });
        }
    }

    // 적 총알 업데이트
    for (let i = enemyBullets.length - 1; i >= 0; i--) {
        enemyBullets[i].y += enemyBullets[i].speed;

        // 플레이어와의 충돌
        if (isColliding(player, enemyBullets[i])) {
            lives--;
            playDamageSound();
            createExplosion(player.x + player.width / 2, player.y + player.height / 2);
            enemyBullets.splice(i, 1);
            if (lives <= 0) {
                endGame();
            }
            continue;
        }

        // 화면 밖인 총알 제거
        if (enemyBullets[i].y > gameHeight) {
            enemyBullets.splice(i, 1);
        }
    }

    // 아이템 업데이트
    for (let i = items.length - 1; i >= 0; i--) {
        items[i].y += items[i].speed;

        // 플레이어와의 충돌
        if (isColliding(player, items[i])) {
            playItemPickupSound();
            if (items[i].type === 'bullet2') {
                if (player.bulletLevel < 2) {
                    player.bulletLevel = 2;
                    score += 50;
                } else if (player.bulletLevel < 3) {
                    player.bulletLevel = 3;
                    score += 100;
                } else {
                    score += 50;
                }
            } else if (items[i].type === 'bullet4') {
                if (player.bulletLevel < 3) {
                    player.bulletLevel = 3;
                    score += 100;
                } else {
                    score += 100;
                }
            }
            items.splice(i, 1);
            continue;
        }

        // 화면 밖인 아이템 제거
        if (items[i].y > gameHeight) {
            items.splice(i, 1);
        }
    }

    // 파티클 업데이트
    for (let i = particles.length - 1; i >= 0; i--) {
        particles[i].x += particles[i].vx;
        particles[i].y += particles[i].vy;
        particles[i].life--;

        if (particles[i].life <= 0) {
            particles.splice(i, 1);
        }
    }

    // UI 업데이트
    document.getElementById('score').textContent = score;
    document.getElementById('lives').textContent = lives;
    document.getElementById('level').textContent = level;
    
    let bulletDisplay = player.bulletLevel === 1 ? '1' : player.bulletLevel === 2 ? '2' : '4';
    document.getElementById('bulletLevel').textContent = bulletDisplay;

    // 레벨 업
    if (score > level * 500) {
        level++;
        gameSpeed += 0.5;
        enemySpawnRate += 10;
    }
}

// 그리기 함수
function draw() {
    // 배경
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, gameWidth, gameHeight);

    // 그리드 배경
    ctx.strokeStyle = 'rgba(0, 255, 0, 0.1)';
    ctx.lineWidth = 1;
    for (let i = 0; i < gameWidth; i += 40) {
        ctx.beginPath();
        ctx.moveTo(i, 0);
        ctx.lineTo(i, gameHeight);
        ctx.stroke();
    }
    for (let i = 0; i < gameHeight; i += 40) {
        ctx.beginPath();
        ctx.moveTo(0, i);
        ctx.lineTo(gameWidth, i);
        ctx.stroke();
    }

    // 플레이어 그리기
    drawPlayer();

    // 총알 그리기
    ctx.fillStyle = '#ffff00';
    bullets.forEach(bullet => {
        ctx.fillRect(bullet.x, bullet.y, bullet.width, bullet.height);
        // 발광 효과
        ctx.shadowColor = '#ffff00';
        ctx.shadowBlur = 10;
    });
    ctx.shadowBlur = 0;

    // 적 그리기
    enemies.forEach(enemy => {
        drawEnemy(enemy);
    });

    // 적 총알 그리기
    ctx.fillStyle = '#ff0000';
    enemyBullets.forEach(bullet => {
        ctx.fillRect(bullet.x, bullet.y, bullet.width, bullet.height);
    });

    // 아이템 그리기
    items.forEach(item => {
        if (item.type === 'bullet2') {
            // 2발 아이템 - 파란색
            ctx.fillStyle = '#0099ff';
            ctx.beginPath();
            ctx.arc(item.x + item.width / 2, item.y + item.height / 2, 10, 0, Math.PI * 2);
            ctx.fill();
            ctx.strokeStyle = '#00ffff';
            ctx.lineWidth = 2;
            ctx.stroke();
            ctx.fillStyle = '#ffffff';
            ctx.font = 'bold 12px Arial';
            ctx.textAlign = 'center';
            ctx.textBaseline = 'middle';
            ctx.fillText('2', item.x + item.width / 2, item.y + item.height / 2);
        } else if (item.type === 'bullet4') {
            // 4발 아이템 - 보라색
            ctx.fillStyle = '#ff00ff';
            ctx.beginPath();
            ctx.arc(item.x + item.width / 2, item.y + item.height / 2, 10, 0, Math.PI * 2);
            ctx.fill();
            ctx.strokeStyle = '#ffff00';
            ctx.lineWidth = 2;
            ctx.stroke();
            ctx.fillStyle = '#ffffff';
            ctx.font = 'bold 12px Arial';
            ctx.textAlign = 'center';
            ctx.textBaseline = 'middle';
            ctx.fillText('4', item.x + item.width / 2, item.y + item.height / 2);
        }
    });

    // 파티클 그리기
    particles.forEach(particle => {
        ctx.fillStyle = `rgba(${particle.r}, ${particle.g}, ${particle.b}, ${particle.life / 50})`;
        ctx.fillRect(particle.x, particle.y, 3, 3);
    });
}

// 플레이어 그리기
function drawPlayer() {
    // 우주선 몸체
    ctx.fillStyle = '#00ff00';
    ctx.beginPath();
    ctx.moveTo(player.x + player.width / 2, player.y);
    ctx.lineTo(player.x + player.width, player.y + player.height);
    ctx.lineTo(player.x, player.y + player.height);
    ctx.closePath();
    ctx.fill();

    // 발광 효과
    ctx.shadowColor = '#00ff00';
    ctx.shadowBlur = 15;
    ctx.stroke();
    ctx.shadowBlur = 0;

    // 윈도우
    ctx.fillStyle = '#ffff00';
    ctx.fillRect(player.x + player.width / 2 - 4, player.y + 8, 8, 8);
}

// 적 그리기
function drawEnemy(enemy) {
    ctx.fillStyle = '#ff0000';
    ctx.beginPath();
    ctx.moveTo(enemy.x, enemy.y);
    ctx.lineTo(enemy.x + enemy.width, enemy.y);
    ctx.lineTo(enemy.x + enemy.width, enemy.y + enemy.height / 2);
    ctx.lineTo(enemy.x + enemy.width / 2, enemy.y + enemy.height);
    ctx.lineTo(enemy.x, enemy.y + enemy.height / 2);
    ctx.closePath();
    ctx.fill();

    // 발광 효과
    ctx.shadowColor = '#ff0000';
    ctx.shadowBlur = 10;
    ctx.stroke();
    ctx.shadowBlur = 0;
}

// 발사 함수
function shoot() {
    playShootSound();
    
    if (player.bulletLevel === 1) {
        // 1발 (중앙)
        bullets.push({
            x: player.x + player.width / 2 - 2,
            y: player.y,
            width: 4,
            height: 15,
            speed: 7
        });
    } else if (player.bulletLevel === 2) {
        // 2발 (좌, 우)
        bullets.push({
            x: player.x + 8 - 2,
            y: player.y,
            width: 4,
            height: 15,
            speed: 7
        });
        bullets.push({
            x: player.x + player.width - 8 - 2,
            y: player.y,
            width: 4,
            height: 15,
            speed: 7
        });
    } else if (player.bulletLevel === 3) {
        // 4발 (좌, 중좌, 중우, 우)
        bullets.push({
            x: player.x + 4 - 2,
            y: player.y,
            width: 4,
            height: 15,
            speed: 7
        });
        bullets.push({
            x: player.x + 12 - 2,
            y: player.y,
            width: 4,
            height: 15,
            speed: 7
        });
        bullets.push({
            x: player.x + player.width - 12 - 2,
            y: player.y,
            width: 4,
            height: 15,
            speed: 7
        });
        bullets.push({
            x: player.x + player.width - 4 - 2,
            y: player.y,
            width: 4,
            height: 15,
            speed: 7
        });
    }
}

// 적 생성 함수
function createEnemy() {
    const x = Math.random() * (gameWidth - 40);
    enemies.push({
        x: x,
        y: -30,
        width: 40,
        height: 30,
        speed: gameSpeed,
        vx: (Math.random() - 0.5) * 2
    });
}

// 충돌 감지 함수
function isColliding(rect1, rect2) {
    return rect1.x < rect2.x + rect2.width &&
           rect1.x + rect1.width > rect2.x &&
           rect1.y < rect2.y + rect2.height &&
           rect1.y + rect1.height > rect2.y;
}

// 폭발 이펙트
function createExplosion(x, y) {
    for (let i = 0; i < 15; i++) {
        const angle = (Math.random() * Math.PI * 2);
        const speed = Math.random() * 3 + 2;
        particles.push({
            x: x,
            y: y,
            vx: Math.cos(angle) * speed,
            vy: Math.sin(angle) * speed,
            life: 50,
            r: Math.random() * 100 + 155,
            g: Math.random() * 100 + 100,
            b: Math.random() * 50
        });
    }
}

// 게임 오버 함수
function endGame() {
    gameRunning = false;
    document.getElementById('finalScore').textContent = score;
    document.getElementById('gameOver').style.display = 'block';
}

// 초기 화면 표시
window.addEventListener('load', () => {
    document.getElementById('gameStart').style.display = 'flex';
});


export class Food {
    constructor(canvas, x, y) {
        this.canvas = canvas;
        this.context = canvas.getContext("2d");
        this.x = x;
        this.y = y;
    }
  
    render() {
      this.context.fillStyle = "brown";
      this.context.fillRect(this.x, this.y, 10, 10);
    }
  }
  
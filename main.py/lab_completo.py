import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import json
from abc import ABC, abstractmethod

#modelo de classe

class EyeData:
    def __init__(self , sphere=0.0, cylinder=0.0, axis=0, pd=0.0, height=0.0):
        self.sphere = sphere
        self.cylinder = cylinder
        self.axis = axis
        self.pd = pd
        self.height = height

    def to_dict(self):
        return {
            "sphere": self.sphere, "cylinder": self.cylinder, 
            "axis": self.axis, "pd": self.pd, "height": self.height
        }

class Frame:
    def __init__(self, mount_type: str, material: str, model: str, rim: float, bridge: float):
        self.mount_type = mount_type
        self.material = material
        self.model = model
        self.rim = rim
        self.bridge = bridge

    def to_dict(self):
        return self.__dict__

class Lens(ABC):
    def __init__(self, material: str, coatings: list, od: EyeData, os: EyeData):
        self.material = material
        self.coatings = coatings
        self.od = od
        self.os = os

    @abstractmethod
    def get_technical_type(self) -> str:
        pass

    def to_dict(self):
        return {
            "class_name": self.__class__.__name__,
            "technical_type": self.get_technical_type(),
            "material": self.material,
            "coatings": self.coatings,
            "OD": self.od.to_dict(),
            "OS": self.os.to_dict()
        }

class SingleVision(Lens):
    def get_technical_type(self) -> str:
        return "Visão Simples"

class Multifocal(Lens):
    def __init__(self, material: str, coatings: list, od: EyeData, os: EyeData, addition: float, corridor: str):
        super().__init__(material, coatings, od, os)
        self.addition = addition
        self.corridor = corridor

    def get_technical_type(self) -> str:
        return f"Multifocal (Add {self.addition:.2f} | Corr. {self.corridor})"
    
    def to_dict(self):
        data = super().to_dict()
        data['addition'] = self.addition
        data['corridor'] = self.corridor
        return data

class Order:
    def __init__(self, order_id, customer_name, delivery_date, lens: Lens, frame: Frame, notes: str):
        self.order_id = order_id
        self.customer_name = customer_name
        self.delivery_date = delivery_date
        self.lens = lens
        self.frame = frame
        self.notes = notes


# BANCO DE DADOS (DATABASE)


class LabDAO:
    def __init__(self):
        self.conn = sqlite3.connect("lab_optico_unico.db")
        self.cursor = self.conn.cursor()
        self._setup_db()
    
    def _setup_db(self):
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                delivery_date TEXT,
                lens_summary TEXT,
                lens_json TEXT NOT NULL,
                frame_json TEXT NOT NULL,
                notes TEXT
            )
        """)
        self.conn.commit()

    def save_order(self, order: Order):
        lens_json = json.dumps(order.lens.to_dict(), ensure_ascii=False)
        frame_json = json.dumps(order.frame.to_dict(), ensure_ascii=False)
        
        self.cursor.execute("""
            INSERT INTO orders (customer_name, delivery_date, lens_summary, lens_json, frame_json, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (order.customer_name, order.delivery_date, order.lens.get_technical_type(), lens_json, frame_json, order.notes))
        self.conn.commit()

    def get_all_orders(self):
        self.cursor.execute("SELECT * FROM orders ORDER BY id DESC")
        return self.cursor.fetchall()


# INTERFACE GRÁFICA (VIEW)


class OpticalSystemPro:
    def __init__(self, root):
        self.root = root
        self.root.title("LabManager PRO - Versão Única")
        self.root.geometry("1100x750")
        
        self.dao = LabDAO()
        
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Bold.TLabel", font=("Segoe UI", 9, "bold"))
        style.configure("Title.TLabel", font=("Segoe UI", 12, "bold"), foreground="#004080")

        self._create_layout()
        self._load_order_list()

    def _create_layout(self):
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        ttk.Label(main_frame, text="Novo Pedido de Laboratório", style="Title.TLabel").pack(anchor="w")

        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, pady=5)

        self.tab_technical = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_technical, text="Prescrição e Lentes")

        self.tab_general = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_general, text="Cliente e Armação")

        self._setup_technical_tab()
        self._setup_general_tab()

        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=10)
        
        btn_save = ttk.Button(btn_frame, text="ENVIAR PEDIDO AO LABORATÓRIO", command=self.process_order)
        btn_save.pack(side=tk.RIGHT, padx=5)

        lbl_list = ttk.Label(main_frame, text="Pedidos Recentes (Banco de Dados)", style="Bold.TLabel")
        lbl_list.pack(anchor="w", pady=(10,0))
        
        cols = ("ID", "Customer", "Lens", "Frame", "Delivery")
        self.tree = ttk.Treeview(main_frame, columns=cols, show='headings', height=6)
        
        self.tree.heading("ID", text="Cod")
        self.tree.column("ID", width=40)
        self.tree.heading("Customer", text="Cliente")
        self.tree.heading("Lens", text="Lente / Resumo")
        self.tree.column("Lens", width=300)
        self.tree.heading("Frame", text="Armação")
        self.tree.heading("Delivery", text="Prev. Entrega")
        
        self.tree.pack(fill=tk.X, expand=False)

    def _setup_technical_tab(self):
        frame = self.tab_technical
        
        grp_presc = ttk.LabelFrame(frame, text="Dioptrias (Prescrição)", padding=10)
        grp_presc.pack(fill=tk.X, padx=10, pady=5)

        headers = ["Olho", "Esférico", "Cilíndrico", "Eixo", "DNP (mm)", "Altura (mm)"]
        for col, text in enumerate(headers):
            ttk.Label(grp_presc, text=text, style="Bold.TLabel").grid(row=0, column=col, padx=5, pady=5)

        ttk.Label(grp_presc, text="OD (Direito)", foreground="blue").grid(row=1, column=0)
        self.spin_od_sph = self._create_degree_spinbox(grp_presc, 1, 1)
        self.spin_od_cyl = self._create_degree_spinbox(grp_presc, 1, 2)
        self.ent_od_axis = ttk.Entry(grp_presc, width=5); self.ent_od_axis.grid(row=1, column=3)
        self.ent_od_pd   = ttk.Entry(grp_presc, width=6); self.ent_od_pd.grid(row=1, column=4)
        self.ent_od_ht   = ttk.Entry(grp_presc, width=6); self.ent_od_ht.grid(row=1, column=5)

        ttk.Label(grp_presc, text="OE (Esquerdo)", foreground="blue").grid(row=2, column=0)
        self.spin_os_sph = self._create_degree_spinbox(grp_presc, 2, 1)
        self.spin_os_cyl = self._create_degree_spinbox(grp_presc, 2, 2)
        self.ent_os_axis = ttk.Entry(grp_presc, width=5); self.ent_os_axis.grid(row=2, column=3)
        self.ent_os_pd   = ttk.Entry(grp_presc, width=6); self.ent_os_pd.grid(row=2, column=4)
        self.ent_os_ht   = ttk.Entry(grp_presc, width=6); self.ent_os_ht.grid(row=2, column=5)

        grp_type = ttk.LabelFrame(frame, text="Especificações da Lente", padding=10)
        grp_type.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(grp_type, text="Tipo de Lente:").grid(row=0, column=0, sticky="w")
        self.var_lens_type = tk.StringVar(value="SingleVision")
        r1 = ttk.Radiobutton(grp_type, text="Visão Simples", variable=self.var_lens_type, value="SingleVision", command=self._toggle_multi)
        r2 = ttk.Radiobutton(grp_type, text="Multifocal", variable=self.var_lens_type, value="Multifocal", command=self._toggle_multi)
        r1.grid(row=0, column=1); r2.grid(row=0, column=2)

        ttk.Label(grp_type, text="Adição:").grid(row=0, column=3, padx=(20, 5))
        self.spin_add = ttk.Spinbox(grp_type, from_=0.0, to=4.0, increment=0.25, format="%.2f", width=6, state="disabled")
        self.spin_add.grid(row=0, column=4)
        
        ttk.Label(grp_type, text="Corredor (Multi):").grid(row=0, column=5, padx=(10,5))
        self.combo_corridor = ttk.Combobox(grp_type, values=["Padrão", "Curto", "Extra Curto"], width=10, state="disabled")
        self.combo_corridor.grid(row=0, column=6)

        grp_mat = ttk.LabelFrame(frame, text="Material e Tratamentos", padding=10)
        grp_mat.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(grp_mat, text="Material Base:").grid(row=0, column=0, sticky="w")
        self.combo_material = ttk.Combobox(grp_mat, values=[
            "Resina CR-39", "Policarbonato", "Resina 1.67", 
            "Resina 1.74", "Trivex", "Cristal (Vidro)"
        ], width=25)
        self.combo_material.current(0)
        self.combo_material.grid(row=0, column=1, padx=5, sticky="w")

        ttk.Label(grp_mat, text="Tratamentos Opcionais:").grid(row=1, column=0, sticky="nw", pady=5)
        
        self.check_vars = {}
        treatments = ["Antirreflexo (AR)", "Antirrisco", "Fotossensível", "Blue Control", "Coloração/Solar"]
        frame_checks = ttk.Frame(grp_mat)
        frame_checks.grid(row=1, column=1, sticky="w")
        
        for i, t in enumerate(treatments):
            var = tk.IntVar()
            chk = ttk.Checkbutton(frame_checks, text=t, variable=var)
            chk.pack(anchor="w")
            self.check_vars[t] = var

    def _setup_general_tab(self):
        frame = self.tab_general
        
        grp_cli = ttk.LabelFrame(frame, text="Dados do Cliente", padding=10)
        grp_cli.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(grp_cli, text="Nome Completo:").grid(row=0, column=0, sticky="w")
        self.ent_name = ttk.Entry(grp_cli, width=50)
        self.ent_name.grid(row=0, column=1, sticky="w", padx=5)

        ttk.Label(grp_cli, text="Data Entrega:").grid(row=0, column=2, sticky="w", padx=10)
        self.ent_date = ttk.Entry(grp_cli, width=15)
        self.ent_date.grid(row=0, column=3, sticky="w")

        grp_frame = ttk.LabelFrame(frame, text="Dados da Armação", padding=10)
        grp_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(grp_frame, text="Tipo de Montagem:").grid(row=0, column=0, sticky="w")
        self.combo_frame_type = ttk.Combobox(grp_frame, values=["Aro Fechado", "Fio de Nylon (Supra)", "Parafusada (Balgriff)"], width=20)
        self.combo_frame_type.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(grp_frame, text="Material:").grid(row=0, column=2, sticky="w")
        self.combo_frame_mat = ttk.Combobox(grp_frame, values=["Metal", "Acetato", "Titanium", "Injetado", "Madeira"], width=15)
        self.combo_frame_mat.grid(row=0, column=3, padx=5)

        ttk.Label(grp_frame, text="Formato:").grid(row=1, column=0, sticky="w")
        self.combo_frame_model = ttk.Combobox(grp_frame, values=["Retangular", "Redondo", "Gatinho", "Aviador", "Oval"], width=20)
        self.combo_frame_model.grid(row=1, column=1, padx=5)

        ttk.Label(grp_frame, text="Medidas (mm) ->").grid(row=2, column=0, sticky="e")
        frame_measures = ttk.Frame(grp_frame)
        frame_measures.grid(row=2, column=1, columnspan=3, sticky="w")
        
        ttk.Label(frame_measures, text="Aro:").pack(side=tk.LEFT)
        self.ent_rim = ttk.Entry(frame_measures, width=5)
        self.ent_rim.pack(side=tk.LEFT, padx=2)
        
        ttk.Label(frame_measures, text="Ponte:").pack(side=tk.LEFT, padx=(10,0))
        self.ent_bridge = ttk.Entry(frame_measures, width=5)
        self.ent_bridge.pack(side=tk.LEFT, padx=2)

        ttk.Label(frame, text="Observações de Montagem:").pack(anchor="w", padx=15, pady=(10,0))
        self.ent_notes = ttk.Entry(frame, width=80)
        self.ent_notes.pack(padx=15, pady=5, anchor="w")

    def _create_degree_spinbox(self, parent, r, c):
        sb = ttk.Spinbox(parent, from_=-20.0, to=20.0, increment=0.25, format="%.2f", width=8)
        sb.set(0.00)
        sb.grid(row=r, column=c, padx=2, pady=2)
        return sb

    def _toggle_multi(self):
        state = "normal" if self.var_lens_type.get() == "Multifocal" else "disabled"
        self.spin_add.config(state=state)
        self.combo_corridor.config(state=state)

    def process_order(self):
        try:
            od = EyeData(
                sphere=float(self.spin_od_sph.get()), 
                cylinder=float(self.spin_od_cyl.get()),
                axis=int(self.ent_od_axis.get() or 0), 
                pd=float(self.ent_od_pd.get() or 0),
                height=float(self.ent_od_ht.get() or 0)
            )
            os = EyeData(
                sphere=float(self.spin_os_sph.get()), 
                cylinder=float(self.spin_os_cyl.get()),
                axis=int(self.ent_os_axis.get() or 0), 
                pd=float(self.ent_os_pd.get() or 0),
                height=float(self.ent_os_ht.get() or 0)
            )

            selected_treatments = [name for name, var in self.check_vars.items() if var.get() == 1]
            material = self.combo_material.get()
            
            lens_obj = None
            if self.var_lens_type.get() == "Multifocal":
                addition = float(self.spin_add.get())
                corridor = self.combo_corridor.get()
                lens_obj = Multifocal(material, selected_treatments, od, os, addition, corridor)
            else:
                lens_obj = SingleVision(material, selected_treatments, od, os)

            frame_obj = Frame(
                mount_type=self.combo_frame_type.get(),
                material=self.combo_frame_mat.get(),
                model=self.combo_frame_model.get(),
                rim=float(self.ent_rim.get() or 0),
                bridge=float(self.ent_bridge.get() or 0)
            )

            name = self.ent_name.get()
            if not name: raise ValueError("Nome do cliente é obrigatório")
            
            order = Order(None, name, self.ent_date.get(), lens_obj, frame_obj, self.ent_notes.get())

            self.dao.save_order(order)
            
            messagebox.showinfo("Sucesso", "Pedido enviado para o Laboratório (DB) com sucesso!")
            self._load_order_list()
            
        except ValueError as e:
            messagebox.showerror("Erro de Validação", f"Verifique os dados digitados.\n{e}")

    def _load_order_list(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        
        orders = self.dao.get_all_orders()
        for r in orders:
            frame_dict = json.loads(r[5]) 
            desc_frame = f"{frame_dict['mount_type']} - {frame_dict['material']}"
            self.tree.insert("", "end", values=(r[0], r[1], r[3], desc_frame, r[2]))


# EXECUÇÃO PRINCIPAL


if __name__ == "__main__":
    root = tk.Tk()
    
    try: 
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except: 
        pass
    
    app = OpticalSystemPro(root)
    root.mainloop()